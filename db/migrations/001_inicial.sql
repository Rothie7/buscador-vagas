-- 001_inicial: copiado literalmente de documentacao/DOC-05-modelo-fisico.md §2 (v1.0).
-- Nao editar depois de aplicado: mudanca de esquema entra como arquivo novo (DOC-05 §5).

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
