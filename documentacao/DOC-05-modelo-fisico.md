# DOC-05 - Modelo de dados físico
Projeto: buscador-vagas
Versão: 1.5 (aprovada)
Data: 2026-11-28
Papel: o esquema do banco tal como será criado; a migração copia este DDL.
Consumidores: quem escreve `db/migrations/`.
Histórico: v0.1 (2026-11-27, Renan): primeira versão, substituindo a migração escrita antes das specs. v0.2 (2026-11-28, Renan): `check` da área, `snippet`, `search_scope`, `normalized_at`, `batch_id` no lugar de `run_started_at`, `schema_migrations` com RLS, sem `pg_trgm`; retenção pela última vez vista (§4). v0.3 (2026-11-28, Renan): `schema_migrations` com `if not exists` (CQ-05-08); função `db_size_bytes()` para a saúde (CQ-05-09); revisão técnica 3. v1.0 (2026-11-29, Renan): aprovada sem mudança de conteúdo. v1.1 (2026-11-29, na T1.2): §2.1, migração 002 e CQ-05-10, porque o Supabase concede execute a anon em função nova; achado pelo teste de CQ-05-09. v1.2 (2026-11-29): §2.2, migração 003 (`banco_de_talentos` em `discard_reason`, EF-11). v1.3 (2026-11-29, na onda 3): §2.3, migração 004 (`saude_classificacao()`). v1.4 (2026-12-01, Renan): §2.4, migração 005: `pg_cron` dispara a coleta às 06:17 (AD-30). v1.5 (2026-12-31, Renan): §4, retenção decidida (AD-34).
Aprovação: Renan, 2026-11-29 («documentação aprovada»).
Deriva de: DOC-03 §3 a §5; revisão técnica 2, itens 7 e 10.
Regido por: `CEREBRO\metodos\PADRAO-ouro.md`.

## 1. Convenções físicas

- Postgres do Supabase, esquema `public`.
- Nomes em inglês, `snake_case`, iguais aos de DOC-03.
- Toda tabela com RLS ligado e nenhuma policy; os papéis `anon` e `authenticated` sem privilégio. O coletor entra pela conexão direta; o site lê no servidor com a chave de serviço.

## 2. DDL

```sql
create type work_mode as enum ('remoto', 'hibrido', 'presencial', 'nao_informada');
create type date_precision as enum ('exata', 'relativa', 'atualizacao', 'primeira_vez_vista');
create type contract_type as enum ('clt', 'pj', 'estagio', 'aprendiz', 'temporario', 'autonomo', 'cooperado', 'nao_informado');
create type seniority_level as enum ('estagio', 'junior', 'pleno', 'senior', 'especialista', 'lideranca', 'nao_informada');
create type salary_period as enum ('mes', 'hora', 'dia', 'ano');
create type search_scope as enum ('rj', 'remoto_br');
create type run_status as enum ('rodando', 'ok', 'erro', 'bloqueado', 'pulada');
create type discard_reason as enum ('fora_do_rj', 'sem_link', 'sem_titulo');

create table if not exists schema_migrations (
    name        text primary key,
    applied_at  timestamptz not null default now()
);

create table jobs (
    id              bigint generated always as identity primary key,
    title           text not null check (title <> ''),
    company         text,
    snippet         text check (char_length(snippet) <= 300),
    area            text not null check (area in (
                        'Tecnologia', 'Logística', 'Transporte', 'Serviços gerais', 'Educação', 'Saúde',
                        'Administrativo', 'Financeiro e contábil', 'Comercial e vendas', 'Atendimento',
                        'Marketing e comunicação', 'Recursos humanos', 'Engenharia', 'Indústria e produção',
                        'Construção civil', 'Alimentação e hotelaria', 'Varejo', 'Jurídico', 'Outras')),
    area_rule       text not null check (area_rule in ('dicionario', 'palavra_chave', 'fonte', 'busca', 'reserva')),
    role_canonical  text not null,
    work_mode       work_mode not null,
    contract        contract_type not null,
    seniority       seniority_level not null,
    salary_min      numeric(12, 2),
    salary_max      numeric(12, 2),
    salary_period   salary_period,
    salary_text     text,
    city            text,
    state           char(2),
    region          text not null,
    location_text   text,
    url             text not null check (url <> ''),
    published_at    timestamptz not null,
    date_precision  date_precision not null,
    sources         text[] not null check (cardinality(sources) >= 1),
    dedup_key       text not null,
    first_seen_at   timestamptz not null default now(),
    updated_at      timestamptz not null default now(),
    check (salary_min is null or salary_max is null or salary_min <= salary_max),
    check ((salary_min is null and salary_max is null) = (salary_period is null))
);

create index jobs_published_idx on jobs (published_at desc, first_seen_at desc, id desc);
create index jobs_area_idx on jobs (area);
create index jobs_region_idx on jobs (region);
create index jobs_work_mode_idx on jobs (work_mode);
create index jobs_contract_idx on jobs (contract);
create index jobs_dedup_key_idx on jobs (dedup_key);

create table raw_jobs (
    id              bigint generated always as identity primary key,
    source          text not null,
    source_job_id   text not null,
    payload         jsonb not null,
    search_area     text not null,
    search_scope    search_scope not null,
    first_seen_at   timestamptz not null default now(),
    last_seen_at    timestamptz not null default now(),
    normalized_at   timestamptz,
    job_id          bigint references jobs (id) on delete set null,
    discard_reason  discard_reason,
    unique (source, source_job_id),
    check (not (job_id is not null and discard_reason is not null))
);

create index raw_jobs_pending_idx on raw_jobs (normalized_at, last_seen_at);
create index raw_jobs_job_id_idx on raw_jobs (job_id);

create table collector_runs (
    id              bigint generated always as identity primary key,
    batch_id        text not null,
    source          text not null,
    started_at      timestamptz not null default now(),
    finished_at     timestamptz,
    jobs_read       integer not null default 0,
    jobs_new        integer not null default 0,
    queries_failed  integer not null default 0,
    status          run_status not null default 'rodando',
    error           text check (char_length(error) <= 4000),
    check ((status = 'rodando') = (finished_at is null))
);

create index collector_runs_source_idx on collector_runs (source, started_at desc);

alter table schema_migrations enable row level security;
alter table jobs enable row level security;
alter table raw_jobs enable row level security;
alter table collector_runs enable row level security;

do $$
begin
    if exists (select 1 from pg_roles where rolname = 'anon') then
        revoke all on schema_migrations, jobs, raw_jobs, collector_runs from anon, authenticated;
    end if;
end $$;

-- tamanho do banco para a página de saúde (SP-05 §6); só a chave de serviço chama
create function db_size_bytes() returns bigint
    language sql stable security definer set search_path = public
    as $$ select pg_database_size(current_database()) $$;

revoke execute on function db_size_bytes() from public;
do $$
begin
    if exists (select 1 from pg_roles where rolname = 'service_role') then
        grant execute on function db_size_bytes() to service_role;
    end if;
end $$;
```

### 2.1 Migração 002: `db_size_bytes()` sem `anon`

O Supabase concede `execute` em toda função nova do esquema `public` a `anon` e `authenticated` (privilégios padrão do projeto), e o `revoke ... from public` acima não tira essas concessões. O teste de CQ-05-09 achou isso em 29/11/2026, logo depois de aplicada a `001`. Como arquivo aplicado não se edita (§5), o conserto é a `002_db_size_sem_anon.sql`:

```sql
do $$
begin
    if exists (select 1 from pg_roles where rolname = 'anon') then
        revoke execute on function db_size_bytes() from anon, authenticated;
    end if;
end $$;
```

- **CQ-05-10** Toda função nova criada em `public` DEVE revogar `execute` de `anon` e `authenticated` explicitamente, e não só de `public`.

### 2.2 Migração 003: descarte de banco de talentos

O Renan decidiu em 29/11 que vaga de banco de talentos fica fora da lista (EF-11). O descarte precisa de um motivo novo:

```sql
alter type discard_reason add value if not exists 'banco_de_talentos';
```

### 2.3 Migração 004: números da classificação para a saúde

A página de saúde mostra as vagas brutas esperando classificação e a hora da última (SP-05 §6). A API do Supabase não compara duas colunas (`normalized_at < last_seen_at`), então a conta mora numa função, como a `db_size_bytes`, executável só pela chave de serviço (CQ-05-10):

```sql
create function saude_classificacao()
    returns table (pendentes bigint, pendente_mais_antiga timestamptz, ultima_classificacao timestamptz)
    language sql stable security definer set search_path = public
    as $$
        select count(*) filter (where normalized_at is null or normalized_at < last_seen_at),
               min(last_seen_at) filter (where normalized_at is null or normalized_at < last_seen_at),
               max(normalized_at)
          from raw_jobs
    $$;

revoke execute on function saude_classificacao() from public;
do $$
begin
    if exists (select 1 from pg_roles where rolname = 'anon') then
        revoke execute on function saude_classificacao() from anon, authenticated;
    end if;
    if exists (select 1 from pg_roles where rolname = 'service_role') then
        grant execute on function saude_classificacao() to service_role;
    end if;
end $$;
```

### 2.4 Migração 005: o banco dispara a coleta diária (AD-30)

O agendamento do GitHub atrasou horas e pulou horários em 30/11 e 01/12. O `pg_cron` do Supabase chama a API do GitHub às 06:17 de Brasília e pede o `coletar` (`workflow_dispatch`). O token do GitHub (só Actions, só este repositório) fica no Vault do Supabase:

```sql
create extension if not exists pg_cron with schema pg_catalog;
create extension if not exists pg_net with schema extensions;

-- o token fica no Vault do Supabase (nome «github_disparo_token»), gravado à mão, nunca no repositório
select cron.schedule(
    'buscador-coleta-diaria',
    '17 9 * * *',
    $job$
    select net.http_post(
        url := 'https://api.github.com/repos/Rothie7/buscador-vagas/actions/workflows/coletar.yml/dispatches',
        headers := jsonb_build_object(
            'Authorization', 'Bearer ' || (select decrypted_secret from vault.decrypted_secrets where name = 'github_disparo_token'),
            'Accept', 'application/vnd.github+json',
            'User-Agent', 'buscador-agendador',
            'X-GitHub-Api-Version', '2022-11-28'),
        body := jsonb_build_object('ref', 'main')
    );
    $job$
);
```

A tabela `schema_migrations` também é criada por `collector.migrate` antes de aplicar o primeiro arquivo, com o mesmo DDL. Por isso as duas criações usam `if not exists`: a migração `001` roda depois da criação feita pelo `migrate` e não DEVE falhar por a tabela já existir.

O site lê o tamanho do banco chamando `db_size_bytes()` pelo `rpc` do Supabase, no servidor, com a chave de serviço. Fora do Supabase (teste local), o `if exists` pula o `grant`.

## 3. O que o banco garante

| # | Operação | Resultado esperado |
|---|---|---|
| CQ-05-01 | `insert` em `raw_jobs` com o mesmo `(source, source_job_id)` de uma linha existente | recusado, `23505` |
| CQ-05-02 | `insert` em `jobs` com `salary_min = 3000` e `salary_max = 2000` | recusado, `23514` |
| CQ-05-03 | `insert` em `raw_jobs` com `job_id` e `discard_reason` preenchidos | recusado, `23514` |
| CQ-05-04 | `select` em `jobs` com o papel `anon` | recusado, `42501` |
| CQ-05-05 | `insert` em `jobs` com `area = 'Esportes'` | recusado, `23514` |
| CQ-05-06 | `insert` em `jobs` com `snippet` de 301 caracteres | recusado, `23514` |
| CQ-05-08 | `python -m collector.migrate` num banco vazio, e de novo no mesmo banco | a primeira aplica a `001` sem erro; a segunda não aplica nada |
| CQ-05-09 | `select db_size_bytes()` com o papel `anon` | recusado, `42501` |

Sabotagem: com o `revoke` comentado, o teste de CQ-05-04 DEVE ficar vermelho.

## 4. Retenção (AD-34)

`python -m collector.retencao`, último passo da rodada; `--simular` conta e desfaz. Os prazos moram em `config/buscas.yaml` (`retencao`), e nenhum pode ficar abaixo de 7 dias, o período padrão do site:

| Dado | Regra |
|---|---|
| Vaga bruta | apagar quando `last_seen_at` passou de 15 dias (a rodada não vê a vaga há 15 dias); a ligada a uma vaga só sai se todas as brutas daquela vaga passaram |
| Vaga | apagar quando não tiver mais nenhuma vaga bruta ligada |
| `collector_runs` | apagar acima de 180 dias |

- **CQ-05-07** A retenção NÃO DEVE apagar vaga cuja alguma vaga bruta ligada foi vista nos últimos 15 dias.

Não vista não quer dizer encerrada: a coleta para nas vagas já conhecidas (SP-01 P5) e o LinkedIn só mostra a última semana, então uma vaga antiga ainda aberta também sai. Se a rodada a vir de novo, ela volta como nova no banco, com a data de publicação da fonte.

## 5. Migrações

`python -m collector.migrate` aplica `db/migrations/*.sql` em ordem de nome, uma vez cada, registrando em `schema_migrations`. Arquivo aplicado NÃO DEVE ser editado; mudança de esquema entra como arquivo novo. A `001_inicial.sql` atual nunca foi aplicada e será reescrita por este DDL (DOC-08 T1.2).

## 6. Pendências

EA-09 (DOC-09).

## 7. Índice das cláusulas

CQ-05-01 a CQ-05-10.
