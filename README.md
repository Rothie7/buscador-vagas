# Job Finder (Buscador de Vagas)

A private job aggregator for Rio de Janeiro. Every day it collects job openings from four Brazilian job boards, classifies and deduplicates them with plain rules, and serves them in a small web app where a recruiter picks the ones to share.

There is **no AI anywhere in the pipeline**: every decision (area, role, work mode, contract, salary, region, duplicates) is a deterministic rule that a test can check.

## What it does

- **Collects** openings from Gupy, Sólides, InfoJobs and LinkedIn, searching 47 terms across 18 job areas, for the state of Rio de Janeiro and remote roles in Brazil.
- **Classifies** each posting: area, canonical role, work mode, contract type, seniority, salary range, city and region (municipalities from official IBGE data).
- **Filters out** what does not belong: on-site jobs outside the state, talent-pool listings, postings without a link.
- **Deduplicates** the same opening found on more than one board into a single card, never merging two jobs that already exist.
- **Shows** the result in a private web app: filters by region, area, work mode, period and contract; cards with everything the posting has; a one-click *Copy* button; and a health page that tracks every collection run.

## How it works

```mermaid
flowchart LR
    A[config/buscas.yaml<br/>terms and sources] --> B[Collectors<br/>one module per board]
    B -->|raw postings| C[(raw_jobs)]
    C --> D[Normalization<br/>rules R1 to R8]
    D --> E[Deduplication<br/>and job assembly]
    E --> F[(jobs)]
    F --> G[Next.js app<br/>on Vercel]
    B -.->|one row per source run| H[(collector_runs)]
    H -.-> G
```

1. **Collection** (`collector/run.py`) runs on GitHub Actions on a schedule (with backup slots that retry only the sources that failed or were rate-limited earlier that day). Sources run one after another; a source that fails or gets rate-limited never stops the others. Raw payloads are stored untouched, so everything can be reprocessed later without collecting again.
2. **Normalization** (`collector/normalize/`) turns each raw posting into a job or a discard, using dictionaries in `config/` and fuzzy matching with `rapidfuzz`.
3. **Deduplication** (`collector/dedup.py`) links each posting to an existing job or a new one, and rebuilds the job from all its postings. Fields that depend on each other (salary, location, area) are always taken whole from a single source. Postings are processed in batches: 4,776 postings in about 17 seconds.
4. **The web app** (`web/`) only reads from the database. Authentication is email and password via Supabase Auth, authorization is checked on the server, and the service key never reaches the browser.

## Tech stack

| Layer | Technology |
|---|---|
| Collectors and rules | Python 3.12+, httpx, PyYAML, rapidfuzz |
| Database and auth | PostgreSQL on Supabase (RLS enabled, no public access) |
| Scheduler | GitHub Actions |
| Web app | Next.js 15, React 19, TypeScript, on Vercel |
| Tests | pytest, vitest |

Everything runs on free tiers.

## Quality

- **Spec-first.** Fourteen documents (scope, glossary, data dictionary, architecture decisions, database schema, security, operations, delivery plan and five functional specs) were written and approved before the first line of code. They live in [`documentacao/`](documentacao/) (in Portuguese).
- **Every rule has examples, and the examples are tests.** Each spec contains tables of normative examples; the test suites copy them line by line.
- **Sabotage checks.** For each critical rule, the code is deliberately broken and the suite must fail, which proves the test actually covers the rule.
- **200+ tests** for the collector (unit tests, plus integration tests against the real database inside a rolled-back transaction) and 30+ for the web app, run on every push.
- **Secret scanning** on every push keeps keys, connection strings, emails and phone numbers out of this public repository.

## Repository layout

```
collector/            Python: collection, normalization, deduplication
  sources/            one module per job board
  normalize/          rules R1 to R8, dictionaries loader, batch runner
  tests/              unit and integration tests, recorded examples
config/               search terms, areas, roles, word maps, IBGE geography
db/migrations/        SQL migrations
web/                  Next.js app (list, filters, cards, health page)
documentacao/         specs and decisions (Portuguese)
.github/workflows/    tests and the daily collection
```

## Running locally

Requirements: Python 3.12+, Node.js 24, and a Supabase project.

```bash
# collector
python -m venv .venv
.venv/Scripts/pip install -e ".[dev]"    # on macOS/Linux: .venv/bin/pip
cp .env.example .env                     # then set DATABASE_URL (Supabase session pooler)
python -m collector.migrate              # create the schema
python -m collector.run                  # collect from the enabled sources
python -m collector.normalize            # classify and deduplicate
pytest -q

# web app
cd web
npm install
# web/.env.local: NEXT_PUBLIC_SUPABASE_URL, NEXT_PUBLIC_SUPABASE_ANON_KEY,
#                 SUPABASE_SERVICE_ROLE_KEY, ALLOWED_EMAILS, MAINTAINER_EMAIL
npm run dev
npx vitest run
```

Sources are switched on and off in `config/buscas.yaml`. Secrets stay in `.env` files and in the GitHub and Vercel settings, never in the repository.
