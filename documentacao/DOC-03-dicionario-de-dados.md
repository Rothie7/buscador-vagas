# DOC-03 - Dicionário de dados
Projeto: buscador-vagas
Versão: 1.1 (aprovada)
Data: 2026-11-28
Papel: fonte única dos tipos, enums, identificadores, entidades, estados e arquivos de configuração; os outros documentos só referenciam.
Consumidores: quem codifica o coletor, a normalização e o site; DOC-05 (modelo físico).
Histórico: v0.1 (2026-11-27, Renan): primeira versão. v0.2 (2026-11-28, Renan): nomes de tipo iguais aos do DDL; área com lista no banco; `snippet`, `search_scope`, `normalized_at`, `batch_id`; `schema_migrations`; data relativa contada de `last_seen_at`; esquemas dos arquivos de `config/` (§10). v0.3 (2026-11-28, Renan): origem de `url`, `published_at` e `sources` em SP-04 D9 e §3; exceção da data da fonte em CQ-03-04; revisão técnica 3. v1.0 (2026-11-29, Renan): aprovada sem mudança de conteúdo. v1.1 (2026-11-29): `discard_reason` ganha `banco_de_talentos` (EF-11, Renan: «banco de talentos fora»).
Aprovação: Renan, 2026-11-29 («documentação aprovada»).
Deriva de: DOC-01; DOC-02; desenho inicial (`historico/desenho-inicial-2026-11-27.md`, §Modelo de dados); revisão técnica 2, itens 5 e 10.
Regido por: `CEREBRO\metodos\PADRAO-ouro.md`.

## 1. Escopo

Rege o formato de todo dado que o sistema grava, lê de `config/` ou mostra. Campo não listado aqui é PROIBIDO no banco e no site.

## 2. Convenções

| Assunto | Regra |
|---|---|
| Codificação | UTF-8 em tudo |
| Data e hora | `timestamptz`, gravada em UTC, sempre pelo relógio do banco (`now()`); o site mostra no fuso `America/Sao_Paulo` |
| Data de publicação | Sempre acompanhada da precisão (§3.2) |
| Dinheiro | `numeric(12,2)` em reais; período em §3.6 |
| Texto normalizado | `norm` de SP-03 §3, para chaves e comparação; o card mostra o texto original |
| Nulo | Só onde a coluna «Nulo» de §5 diz sim; todo enum tem valor de reserva e NÃO DEVE ser nulo |

## 3. Enums

### 3.1 Modalidade (`work_mode`)

| Valor | Significado | No card |
|---|---|---|
| `remoto` | Trabalho de qualquer lugar do Brasil | Remoto |
| `hibrido` | Parte presencial, parte remota | Híbrido |
| `presencial` | No local da empresa | Presencial |
| `nao_informada` | Nenhuma regra decidiu; para a geografia, conta como não remota (SP-03 R7) | Modalidade não informada |

### 3.2 Precisão da data (`date_precision`)

| Valor | Significado | No card |
|---|---|---|
| `exata` | A fonte deu a data de publicação | postada há N dias |
| `relativa` | A fonte deu «há N dias»; a data é `last_seen_at` menos N, recalculada quando o payload muda (SP-03 R8) | postada há cerca de N dias |
| `atualizacao` | A fonte só dá a data da última atualização | atualizada há N dias |
| `primeira_vez_vista` | A fonte não dá data; vale `first_seen_at` da vaga bruta | vista há N dias |

### 3.3 Contrato (`contract_type`)

| Valor | Significado | No card |
|---|---|---|
| `clt` | Carteira assinada | CLT |
| `pj` | Pessoa jurídica | PJ |
| `estagio` | Estágio | Estágio |
| `aprendiz` | Jovem aprendiz | Jovem aprendiz |
| `temporario` | Contrato temporário | Temporário |
| `autonomo` | Autônomo ou freelancer | Autônomo |
| `cooperado` | Cooperativa | Cooperado |
| `nao_informado` | Nenhuma regra decidiu | (não aparece) |

### 3.4 Senioridade (`seniority_level`)

| Valor | No card |
|---|---|
| `estagio` | Estágio |
| `junior` | Júnior |
| `pleno` | Pleno |
| `senior` | Sênior |
| `especialista` | Especialista |
| `lideranca` | Liderança |
| `nao_informada` | (não aparece) |

### 3.5 Área (`area`)

Lista fechada, do desenho inicial do Renan, na ordem abaixo, que também é a ordem do site e do desempate: Tecnologia, Logística, Transporte, Serviços gerais, Educação, Saúde, Administrativo, Financeiro e contábil, Comercial e vendas, Atendimento, Marketing e comunicação, Recursos humanos, Engenharia, Indústria e produção, Construção civil, Alimentação e hotelaria, Varejo, Jurídico, Outras. `Outras` é o valor de reserva. A lista está no `check` do banco (DOC-05) e em `config/areas.yaml`; mudar a lista é migração nova.

### 3.6 Período do salário (`salary_period`)

| Valor | No card |
|---|---|
| `mes` | por mês |
| `hora` | por hora |
| `dia` | por dia |
| `ano` | por ano |

Nulo quando não há valor de salário.

### 3.7 Região (`region`) [EM ABERTO: EA-04]

Texto. Os valores possíveis são os nomes de região de `config/regioes-rj.yaml` e dois fixos. A normalização valida o valor contra o arquivo; o banco não tem `check`, porque a lista depende da EA-04.

| Valor | Quando |
|---|---|
| uma região do arquivo | A cidade da vaga é um município do estado do Rio |
| `Remoto` | Modalidade `remoto` |
| `Não identificada` | Vaga não remota, de busca com escopo `rj`, sem cidade reconhecida e sem UF de outro estado (SP-03 R7 regra 6) |

### 3.8 Escopo da busca (`search_scope`)

| Valor | Significado |
|---|---|
| `rj` | A busca pediu vagas no estado do Rio |
| `remoto_br` | A busca pediu vagas remotas no Brasil |

### 3.9 Status da passagem da fonte (`run_status`)

| Valor | Significado |
|---|---|
| `rodando` | A passagem começou e não terminou |
| `ok` | Terminou; pode ter buscas com erro, contadas em `queries_failed` |
| `erro` | Todas as buscas falharam, ou a fonte não tem coletor, ou o coletor não pôde ser criado |
| `bloqueado` | A fonte recusou com 429 ou 403 em todas as tentativas |
| `pulada` | A fonte não roda nesta rodada por `a_cada_dias` |

### 3.10 Motivo do descarte (`discard_reason`)

| Valor | Significado |
|---|---|
| `fora_do_rj` | Vaga não remota fora do estado do Rio, ou de escopo `remoto_br` sem localidade reconhecida |
| `sem_link` | A fonte não deu o link |
| `sem_titulo` | A fonte não deu o título |
| `banco_de_talentos` | Cadastro para vagas futuras, e não vaga aberta: fica fora da lista (Renan, 29/11; EF-11) |

## 4. Identificadores

| Identificador | Formato | Gerador | Exemplo |
|---|---|---|---|
| `raw_jobs.id`, `jobs.id`, `collector_runs.id` | `bigint` | banco, `generated always as identity` | `31874` |
| `source` | `^[a-z]+$`, um nome de `fontes` em `config/buscas.yaml` | configuração | `gupy` |
| `source_job_id` | texto: o id da vaga na fonte; sem id, o `sha1` da URL | coletor | `8421337` |
| `batch_id` | texto: `GITHUB_RUN_ID` no Actions; `local-` e um UUID na máquina local | workflow ou linha de comando | `12043338771` |
| `dedup_key` | `sha1` hexadecimal (40 caracteres) de `norm(cargo)|norm(empresa)|norm(cidade)`, campo nulo como cadeia vazia | SP-04 D2 | `5f1c...e09a` |

## 5. Entidades

### 5.1 Vaga bruta (`raw_jobs`)

| Campo | Tipo | Nulo | Origem |
|---|---|---|---|
| `id` | bigint | não | banco |
| `source` | text | não | coletor |
| `source_job_id` | text | não | coletor |
| `payload` | jsonb | não | coletor: o objeto da fonte, sem alterar |
| `search_area` | text | não | coletor: a área do termo de busca que achou a vaga primeiro |
| `search_scope` | `search_scope` | não | coletor: o escopo da busca que achou a vaga primeiro |
| `first_seen_at` | timestamptz | não | banco, na inserção |
| `last_seen_at` | timestamptz | não | banco, a cada vez que a vaga é vista |
| `normalized_at` | timestamptz | sim | normalização; nulo até a primeira |
| `job_id` | bigint | sim | SP-04: a vaga em que esta bruta entrou |
| `discard_reason` | `discard_reason` | sim | SP-03 §5: só quando descartada |

Única por `(source, source_job_id)`. `job_id` e `discard_reason` nunca preenchidos juntos.

### 5.2 Vaga (`jobs`)

| Campo | Tipo | Nulo | Origem | No card |
|---|---|---|---|---|
| `id` | bigint | não | banco | não |
| `title` | text | não | fonte | sim |
| `company` | text | sim | fonte | sim |
| `snippet` | text, até 300 caracteres | sim | fonte, quando a listagem traz texto (SP-02 §4) | sim |
| `area` | text, um valor de §3.5 | não | SP-03 R1 | sim |
| `area_rule` | text: `dicionario`, `palavra_chave`, `fonte`, `busca`, `reserva` | não | SP-03 R1 | não |
| `role_canonical` | text | não | SP-03 R2 | não |
| `work_mode` | `work_mode` | não | SP-03 R3 | sim |
| `contract` | `contract_type` | não | SP-03 R4 | sim, se informado |
| `seniority` | `seniority_level` | não | SP-03 R5 | sim, se informada |
| `salary_min` | numeric(12,2) | sim | SP-03 R6 | sim |
| `salary_max` | numeric(12,2) | sim | SP-03 R6 | sim |
| `salary_period` | `salary_period` | sim | SP-03 R6 | sim |
| `salary_text` | text | sim | SP-03 R6: «A combinar» | sim |
| `city` | text | sim | SP-03 R7 | sim |
| `state` | char(2) | sim | SP-03 R7 | sim |
| `region` | text, §3.7 | não | SP-03 R7 | sim |
| `location_text` | text | sim | fonte, quando a cidade não foi reconhecida | sim |
| `url` | text | não | SP-04 D9 e §3 | botão Ver vaga |
| `published_at` | timestamptz | não | SP-04 D9 e §3, sobre SP-03 R8 | sim |
| `date_precision` | `date_precision` | não | idem | sim |
| `sources` | text[] | não | SP-04 D9 e §3 | sim |
| `dedup_key` | text | não | SP-04 D2 | não |
| `first_seen_at` | timestamptz | não | banco | selo «nova» |
| `updated_at` | timestamptz | não | SP-04 | não |

### 5.3 Passagem da fonte (`collector_runs`)

| Campo | Tipo | Nulo | Origem |
|---|---|---|---|
| `id` | bigint | não | banco |
| `batch_id` | text | não | rodada (§4) |
| `source` | text | não | rodada |
| `started_at` | timestamptz | não | banco |
| `finished_at` | timestamptz | sim | nulo enquanto `rodando` |
| `jobs_read` | integer | não | rodada |
| `jobs_new` | integer | não | rodada |
| `queries_failed` | integer | não | rodada |
| `status` | `run_status` | não | rodada |
| `error` | text, até 4.000 caracteres | sim | rodada: os erros das buscas, um por linha |

### 5.4 Migrações aplicadas (`schema_migrations`)

| Campo | Tipo | Nulo | Origem |
|---|---|---|---|
| `name` | text, chave primária | não | `collector.migrate`: o nome do arquivo |
| `applied_at` | timestamptz | não | banco |

## 6. Estados da passagem da fonte

| De | Para | Gatilho |
|---|---|---|
| (início) | `rodando` | a fonte começa na rodada |
| (início) | `pulada` | `a_cada_dias` diz que a fonte não roda hoje (SP-01 CQ-SP01-09); a linha nasce já com `finished_at` |
| `rodando` | `ok` | ao menos uma busca terminou sem erro |
| `rodando` | `erro` | todas as buscas falharam, ou exceção fora das buscas |
| `rodando` | `bloqueado` | `SourceBlocked` |

Nenhuma outra transição. Uma linha em `rodando` há mais de 2 horas é mostrada como erro na saúde (SP-05 CQ-SP05-12).

## 7. Cláusulas

- **CQ-03-01** Campo que não está em §5 é PROIBIDO no banco.
- **CQ-03-02** Todo campo de enum DEVE ter um dos valores de §3; valor fora da lista é PROIBIDO.
- **CQ-03-03** `raw_jobs.payload` DEVE ser o objeto da fonte sem alteração.
- **CQ-03-04** Toda data e hora gravada DEVE vir do relógio do banco, e não do relógio do coletor. Única exceção: `jobs.published_at` com precisão `exata` ou `atualizacao`, que é a data dada pela fonte (SP-03 R8). As precisões `relativa` e `primeira_vez_vista` são contadas de `last_seen_at` e `first_seen_at`, que vêm do banco.

## 8. Pendências

EA-04, EA-06, EA-10 (DOC-09).

## 9. Índice das cláusulas

CQ-03-01, CQ-03-02, CQ-03-03, CQ-03-04.

## 10. Arquivos de configuração

Todos em `config/`, YAML em UTF-8. Os testes NÃO DEVEM ler estes arquivos: leem cópias fixas em `collector/tests/dados/` (SP-03 CQ-SP03-09).

| Arquivo | Esquema | Exemplo |
|---|---|---|
| `buscas.yaml` | `areas: {<área>: [<termo>, ...]}`; `fontes: {<fonte>: {ligada, intervalo_s, a_cada_dias, max_paginas, parar_por_conhecidas, escopos: [rj, remoto_br]}}`; `coleta: {parar_apos_conhecidas, timeout_s, retry_after_max_s}` | `areas: {Administrativo: [assistente administrativo]}` |
| `areas.yaml` | `areas: [{nome, palavras_chave: [<texto>], categorias_fonte: [<texto>]}]`, as 19 na ordem de §3.5 | `{nome: Logística, palavras_chave: [estoquista], categorias_fonte: [Logistics & Warehouse Jobs]}` |
| `cargos.yaml` | `cargos: [{canonico, area, sinonimos: [<texto>]}]` | `{canonico: assistente administrativo, area: Administrativo, sinonimos: [assistente administrativo, assist administrativo]}` |
| `palavras.yaml` | `modalidade: {<fonte>: {<valor da fonte>: <work_mode>}}`; `contrato: {<fonte>: {<valor da fonte>: <contract_type>}}` | `contrato: {adzuna: {permanent: clt}}` |
| `regioes-rj.yaml` | `regioes: [{nome, municipios: [<nome IBGE>]}]`, os 92 municípios do estado, cada um numa região só | depende da EA-04 |
| `municipios-br.yaml` | `{<UF>: [<nome IBGE>]}` para as outras 26 UFs, da tabela oficial do IBGE | `{SP: [São Paulo, Campinas]}` |
| `estados.yaml` | `{<nome do estado>: <UF>}` | `{Rio de Janeiro: RJ, São Paulo: SP}` |
