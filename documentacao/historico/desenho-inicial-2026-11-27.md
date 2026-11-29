# Buscador de Vagas

Buscador/agregador de vagas de emprego para **uso pessoal de uma única pessoa**. Reúne vagas de vários sites, separa por área, cargo, modalidade e salário, mostra a descrição na tela e envia todas as vagas novas pelo Telegram.

Documento de design completo:
Planilha das 18 fontes pesquisadas:
**Artefato central de arquitetura e andamento** (é por onde o Renan acompanha):, fonte em `documentacao/arquitetura.html`.

## Documentação e memória (padrão Lavra)

Ao começar: ler `documentacao/00-roadmap.md` (RETOMAR AQUI) e `CEREBRO\memoria\estado\ESTADO-buscador-vagas.md`.

Ao fechar cada tarefa, nesta ordem:
1. Atualizar `documentacao/arquitetura.html` (andamento, diagramas que mudaram, decisões) e republicar o artefato na mesma URL.
2. Atualizar o RETOMAR AQUI de `documentacao/00-roadmap.md`.
3. Reescrever por cima `CEREBRO\memoria\estado\ESTADO-buscador-vagas.md` e a data da linha do projeto em `CEREBRO\memoria\ESTADO.md`.
4. Decisão nova vira nota no vault (`CEREBRO\memoria\projetos\project-buscador-vagas.md` ou nota própria ligada ao hub `CEREBRO\projetos\buscador-vagas.md`), com o porquê e a linha no `INDICE.md`; documento novo ganha nota-índice em `CEREBRO\specs\buscador-vagas\`. Depois `python CEREBRO\_scripts\projetar-memoria.py` e commit do vault.

O conteúdo de autoridade mora neste repositório; o vault indexa e liga, nunca copia.

## Decisões fixas (não mudar sem perguntar)

- **Determinístico, sem IA.** Nada de LLM em nenhuma etapa. Normalização só com regras, dicionários, regex e `rapidfuzz`.
- **Infra gratuita:** GitHub Actions (coleta), Postgres no Supabase ou Neon (banco), Vercel (site).
- **Stack:** coletores em Python; site em Next.js.
- **Um usuário só:** sem cadastro, sem painel de admin, sem acompanhamento de candidaturas (salvar/candidatei/descartar fica fora do MVP).
- **Cada fonte é um módulo isolado:** se uma quebrar, as outras seguem.
- **Toda vaga tem link direto e data de publicação**, com a precisão da data registrada.

## Arquitetura

```
Fontes → Coletores (Python, GitHub Actions 2x/dia) → Normalização + dedup → Postgres
                                                        ↓                      ↓
                                                 Bot do Telegram        Site Next.js (Vercel, só leitura)
```

- O site só lê do banco; não coleta nada.
- Vercel Hobby não serve para a coleta (cron 1x/dia, função de no máximo 300 s).
- Se o LinkedIn bloquear o IP do GitHub, o coletor dele roda na máquina local gravando no mesmo banco.

## Fontes do MVP

| Fonte | Como coletar | Link | Data de publicação | Descrição |
| --- | --- | --- | --- | --- |
| Gupy | Endpoint público `portal.api.gupy.io/api/v1/jobs?jobName={termo}&offset=0` (jobName obrigatório) | `jobUrl` | `publishedDate` | Vem no endpoint |
| LinkedIn | Endpoint de convidado `linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords=&location=&start=` ou JobSpy. Modalidade: `f_WT` 1 presencial, 2 remoto, 3 híbrido | `linkedin.com/jobs/view/{id}` | `<time datetime>` no card | 1 requisição extra por vaga |
| Sólides | MCP público `mcp.solides.com.br/ats/candidate` | A confirmar | A confirmar | A confirmar |
| Adzuna | API oficial grátis (~1.000 chamadas/mês): `api.adzuna.com/v1/api/jobs/br/search/1?app_id=&app_key=&what=` | `redirect_url` | `created` | Só trecho |
| Jooble | API oficial grátis: `POST jooble.org/api/{chave}` | `link` | `updated` (atualização, não original) | Só trecho |
| Indeed | JobSpy (`site_name='indeed'`, `country_indeed='Brazil'`) | `job_url` | `date_posted` | Completa |
| Catho | Scraping de `catho.com.br/vagas/{termo}/{cidade-uf}/` | URL da vaga | Na página da vaga | 1 requisição extra por vaga |
| InfoJobs | Scraping das páginas de busca | URL da vaga | Relativa ("Há 3 dias") | 1 requisição extra por vaga |

Os nomes de campo de LinkedIn e o filtro `f_WT` não foram confirmados em documentação: validar na primeira chamada de teste.

Fase 2 (fora do MVP): Google Vagas, Glassdoor, Vagas.com, Empregos.com.br, InHire, Greenhouse, Lever, Ashby, Quickin e páginas de carreira via JSON-LD `JobPosting`.

## Coleta

- Interface comum:
  ```python
  class Collector(Protocol):
      source: str
      def collect(self, query: SearchQuery) -> Iterable[RawJob]: ...
  ```
- `RawJob` guarda o que a fonte entregou sem interpretar, incluindo o payload original em JSON (permite reprocessar sem coletar de novo).
- Intervalo mínimo configurável entre requisições por fonte; recuo exponencial em erro 429; desiste da fonte na rodada após 3 tentativas.
- Coleta incremental: para de paginar ao encontrar vagas já conhecidas.
- Descrição completa: buscar o detalhe só das vagas novas.
- Termos, localidades e fontes ligadas em `config/buscas.yaml`.

## Normalização (determinística)

| Campo | Regra | Fallback |
| --- | --- | --- |
| Área | 1) área do cargo no dicionário → 2) categoria da fonte → 3) palavras-chave no título | "Outras" |
| Cargo canônico | Texto normalizado + dicionário de sinônimos; `rapidfuzz` como desempate | "Outro" |
| Senioridade | Palavras-chave (estagiário, júnior, pleno, sênior, especialista, liderança; Jr/Pl/Sr, I/II/III) | "Não informada" |
| Modalidade | Campo da fonte; senão regex (remoto/home office, híbrido/semipresencial, presencial) | "Não informada" |
| Salário | Regex: "R$ 5.000", "de R$ 3.001 a R$ 4.000", "até R$ 2.000", "/hora" → min, max, período | "A combinar" / "Não informado", nunca estimar |
| Contrato | CLT, PJ, estágio, temporário, cooperado | "Não informado" |
| Localidade | Tabela de cidades/UFs do IBGE; "Remoto" separado | Texto original |
| Data | Exata da fonte; relativa = data da coleta − N dias | Data da primeira coleta |

- `date_precision`: `exata`, `relativa`, `atualizacao`, `primeira_vez_vista`.
- Áreas: Tecnologia, Logística, Transporte, Serviços gerais, Educação, Saúde, Administrativo, Financeiro e contábil, Comercial e vendas, Atendimento, Marketing e comunicação, Recursos humanos, Engenharia, Indústria e produção, Construção civil, Alimentação e hotelaria, Varejo, Jurídico, Outras. Ficam em `config/areas.yaml`.
- **Dedup:** mesma fonte por `(source, source_job_id)`; entre fontes por `hash(cargo normalizado + empresa normalizada + cidade)` e similaridade de título ≥ 90 no `rapidfuzz`. Fica o link mais direto (empresa/ATS antes de agregador) e a data mais antiga; demais fontes em `sources`.
- Comando de reprocessamento renormaliza tudo a partir de `raw_jobs`.

## Modelo de dados (Postgres)

- `raw_jobs`: id, source, source_job_id (único com source), payload jsonb, first_seen_at, last_seen_at, job_id.
- `jobs`: id, title, company, area, area_rule, role_canonical, seniority, work_mode (enum), salary_min, salary_max, salary_period, contract, city, state, url, published_at, date_precision, description, description_is_full, sources text[], dedup_key, status (ativa/encerrada), notified_at, first_seen_at.
- `collector_runs`: fonte, início, fim, vagas lidas, novas, status (ok/erro/bloqueado), erro.
- `role_dictionary`: sinônimo → cargo canônico → área (ou YAML versionado).
- Índices: `jobs(status, published_at desc)`, `jobs(area)`, `jobs(role_canonical)`, `jobs(work_mode)`, `jobs(dedup_key)`, `pg_trgm` em `title`.

## Site (Next.js na Vercel)

- Filtros na URL: texto, área, cargo, senioridade, modalidade, salário mínimo, "só com salário", localidade, contrato, fonte, período (24 h / 7 / 30 dias).
- Ordenação: mais recentes (padrão) ou maior salário.
- Fileira de áreas no topo com contagem; toque filtra.
- Card: título, empresa, cidade/UF, área, modalidade, salário, "postada há X dias" ("cerca de" se a data não for exata), fontes, botão **Ver vaga** (nova aba), selo "nova".
- Tocar no card abre a vaga completa com descrição: painel lateral no computador, tela cheia no celular, rota `/vaga/{id}`. Aviso de "descrição parcial" quando `description_is_full = false`.
- **Acesso só para a usuária:** magic link do Supabase Auth + allowlist de um único e-mail + middleware do Next.js bloqueando tudo; tabelas sem acesso público, leitura só pelo servidor.
- `/saude`: última coleta por fonte, vagas lidas/novas, erro; amarelo com 3 rodadas sem vagas novas, vermelho com erro.

## Telegram

- Bot do @BotFather; token nos segredos do GitHub Actions; só responde ao `chat_id` da usuária.
- Ao fim de cada rodada, envia vagas novas, ativas e deduplicadas, e marca `notified_at`.
- Até 30 vagas na rodada: uma mensagem por vaga, 1 s de intervalo. Acima de 30: mensagens com 10 vagas cada.
- A primeira carga não é enviada (tudo marcado como notificado).
- Mensagem: título — empresa; local · modalidade; salário · contrato; "postada há X dias" · fonte; botão "Ver vaga". Sem descrição.
- Falha de uma fonte em 2 rodadas seguidas → aviso para o `chat_id` do desenvolvedor.

## Operação (GitHub Actions)

| Workflow | Quando | O que faz |
| --- | --- | --- |
| `coletar` | 2x por dia (ex.: 7h e 17h) | Coleta, normaliza, deduplica, envia Telegram |
| `checar-links` | 1x por dia, madrugada | 404/410 ou redirect para a busca = falha; 2 falhas em dias diferentes → `encerrada` |
| `testes` | A cada push | Testes das regras de normalização |

Limpeza: apagar `raw_jobs` e vagas encerradas com mais de 90 dias se o banco gratuito apertar.

## Estrutura do repositório

```
buscador-vagas/
├── collector/
│   ├── sources/          # um arquivo por fonte
│   ├── normalize/        # área, cargo, salário, modalidade, datas
│   ├── dedup.py
│   ├── notify_telegram.py
│   ├── check_links.py
│   ├── run.py
│   └── tests/            # exemplos reais de cada fonte
├── web/                  # Next.js
│   ├── app/
│   └── middleware.ts
├── db/migrations/
├── config/
│   ├── buscas.yaml
│   ├── cargos.yaml       # sinônimos e área de cada cargo
│   └── areas.yaml        # áreas e palavras-chave
└── .github/workflows/
```

## Plano de implementação (80–140 h)

1. Base (10–15 h): repositório, banco, `config/buscas.yaml`, contrato do coletor.
2. Primeiras fontes (15–25 h): Gupy e Adzuna de ponta a ponta.
3. Normalização (15–25 h): dicionários, regex, áreas, datas, dedup, com testes.
4. Site (15–25 h): lista, filtros, áreas, descrição na tela, login restrito.
5. Telegram (5–10 h).
6. Demais fontes (15–30 h): Sólides, Jooble, Indeed, Catho, InfoJobs e por último LinkedIn.
7. Operação (5–10 h): checagem de links, painel de saúde, avisos de falha.

Ao fim da etapa 5 já existe um buscador usável com 2 fontes, site e Telegram.
