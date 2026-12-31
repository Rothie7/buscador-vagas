# DOC-04 - Arquitetura e decisões
Projeto: buscador-vagas
Versão: 1.8 (aprovada)
Data: 2026-11-28
Papel: o esqueleto do sistema e o registro das decisões que o código não pode reabrir.
Consumidores: quem monta a estrutura do repositório; quem codifica qualquer módulo; o Renan, que decide.
Histórico: v0.1 (2026-11-27, Renan): primeira versão; AD-01 a AD-15 do Renan, AD-16 a AD-19 propostas. v0.2 (2026-11-28, Renan): AD-16 a AD-19 decididas; AD-10 com trecho no card; AD-20 (nunca estimar); AD-21 proposta (uma passagem por fonte em job próprio); AD-22 a AD-24 com as decisões de 28/11. v0.3 (2026-11-28, Renan): AD-21 recusada (um job só, fontes em sequência); AD-25 (remota pelo filtro da fonte); duração da rodada pelo teto real do GitHub; revisão técnica 3. v1.0 (2026-11-29, Renan): aprovada sem mudança de conteúdo. v1.1 (2026-11-29, na T2.4): AD-26 (a Adzuna sai, a Jooble entra na onda 2); AD-07 e AD-24 anotadas. v1.2 (2026-11-30, Renan): AD-27 (botão Copiar e visual aprovado). v1.3 (2026-11-30, Renan): AD-28 (a usuária na equipe do Supabase, no lugar do SMTP próprio). v1.4 (2026-11-30, Renan): AD-29 (login com e-mail e senha). v1.5 (2026-12-01, Renan): AD-30 (o Supabase dispara a coleta). v1.6 (2026-12-01, Renan): AD-31 (o filtro de remoto do LinkedIn não vale). v1.7 (2026-12-01, Renan): AD-32 (a descrição pela página da vaga). v1.8 (2026-12-31, Renan): AD-33 (a reserva repete só a fonte que falta) e AD-34 (retenção).
Aprovação: documento aprovado pelo Renan em 2026-11-29 («documentação aprovada»); AD `decidida` vale; AD `proposta` NÃO autoriza implementação até o Renan aprovar.
Deriva de: DOC-01; desenho inicial (`historico/desenho-inicial-2026-11-27.md`); nota `CEREBRO\memoria\projetos\project-buscador-vagas.md`; `historico/revisao-tecnica-1-codigo-2026-11-27.md`; `historico/revisao-tecnica-2-documentacao-2026-11-28.md`.
Regido por: `CEREBRO\metodos\PADRAO-ouro.md`.

## 1. Princípios invariantes

| # | Princípio | Origem |
|---|---|---|
| P1 | Nada de IA: regras, dicionários, regex e `rapidfuzz` | AD-01 |
| P2 | O banco é a única fronteira: o coletor escreve, o site só lê | AD-05 |
| P3 | Cada fonte é um módulo isolado; a falha de uma não para as outras | AD-06 |
| P4 | O bruto fica guardado sem interpretação; a vaga se recalcula a partir dele | AD-17 |
| P5 | Campo ausente fica com o valor de reserva; nunca se estima | AD-20 |

## 2. Visão geral

```
config/buscas.yaml ─► passagem gupy ─► passagem jooble ─► ... ─► raw_jobs ─► normalizar (SP-03) ─► gravar vaga (SP-04) ─► jobs
                      (em sequência, cada uma isolada)               │                                                      │
                                                            collector_runs ─────────────────────────► site (Vercel, só leitura)
                                                                                     ▲
                                                               link mágico (Supabase Auth) + lista de acesso
```

## 3. Componentes

| Componente | Onde roda | Lê | Escreve | Spec |
|---|---|---|---|---|
| Rodada de coleta (`collector/run.py`), uma passagem por fonte em sequência | GitHub Actions, job `coletar`, passo `fontes` | `config/buscas.yaml`, `collector_runs` | `raw_jobs`, `collector_runs` | SP-01 |
| Coletores (`collector/sources/*.py`) | dentro da passagem | as fontes | nada | SP-02 |
| Cliente HTTP (`collector/http.py`) | dentro da passagem | as fontes | nada | SP-01 §6 |
| Normalização (`collector/normalize/`) | GitHub Actions, job `coletar`, passo `normalizar` | `raw_jobs`, `config/*.yaml` | `raw_jobs.normalized_at`, `raw_jobs.discard_reason` | SP-03 |
| Gravação da vaga (`collector/dedup.py`) | passo `normalizar` | `jobs`, `raw_jobs` | `jobs`, `raw_jobs.job_id` | SP-04 |
| Site (`web/`) | Vercel | `jobs`, `collector_runs`, contagens de `raw_jobs`, tamanho do banco | nada | SP-05 |
| Login | Supabase Auth | e-mail | sessão | DOC-06 |

## 4. Estrutura do repositório

```
buscador-vagas/
├── regras de trabalho do projeto
├── documentacao/          # 00-roadmap, DOC-01 a DOC-09, SP-01 a SP-05, arquitetura.html, historico/
├── collector/
│   ├── models.py  http.py  config.py  store.py  run.py  migrate.py  reprocess.py
│   ├── sources/           # um arquivo por fonte
│   ├── normalize/         # text.py (norm), area.py, role.py, work_mode.py, contract.py, seniority.py, salary.py, region.py, dates.py, run.py
│   ├── dedup.py
│   └── tests/  dados/  exemplos/
├── db/migrations/
├── config/  buscas.yaml  areas.yaml  cargos.yaml  palavras.yaml  regioes-rj.yaml  municipios-br.yaml  estados.yaml
├── web/                   # Next.js
└── .github/workflows/  testes.yml  coletar.yml
```

## 5. Dependências externas

| Dependência | Para quê | O que bloqueia enquanto não existe |
|---|---|---|
| Projeto no Supabase e `DATABASE_URL` | banco e login | toda rodada real; o site |
| A usuária na equipe do projeto no Supabase (AD-28) | o link mágico chegar a ela | o login dela |
| Chave da Jooble com acesso ao Brasil [EM ABERTO: EA-02] | fonte Jooble | só a Jooble |
| Repositório público no GitHub | Actions e cron | a rodada agendada |
| Projeto na Vercel | o site | o site |

## 6. Decisões

| AD | Status | Data, quem | Decisão | Porquê |
|---|---|---|---|---|
| AD-01 | decidida | desenho inicial, Renan | Determinístico, sem IA em nenhuma etapa | decisão fixa do desenho |
| AD-02 | decidida | desenho inicial, Renan | Infraestrutura gratuita: GitHub Actions, Supabase, Vercel | decisão fixa do desenho |
| AD-03 | decidida | desenho inicial, Renan | Coletores em Python, site em Next.js | decisão fixa do desenho |
| AD-04 | decidida | 27/11, Renan | Banco e login no Supabase, e não no Neon | o login por link mágico é do Supabase Auth |
| AD-05 | decidida | desenho inicial, Renan | O site só lê do banco; não coleta nada | a Vercel Hobby tem cron 1x/dia e função de até 300 s |
| AD-06 | decidida | desenho inicial, Renan | Cada fonte é um módulo isolado | se uma quebrar, as outras seguem |
| AD-07 | decidida | 27/11, Renan | Uma rodada por dia; a Adzuna a cada 2 dias (a parte da Adzuna caiu com a AD-26) | «estaremos confortáveis com 1 busca por dia»; a cota da Adzuna não cabe todo dia |
| AD-08 | decidida | 27/11, Renan | Busca ampla por área, com catálogo de termos por área | «o intuito é divulgação de vagas de emprego, então a busca por área é a ideal» |
| AD-09 | decidida | 27/11, Renan | Sem teto de vagas no banco | «sem teto, ela escolhe no site» |
| AD-10 | decidida | 27/11 e 28/11, Renan | Sem página de vaga e sem buscar descrição completa; o card mostra o resumo, o trecho que a listagem já traz (até 300 caracteres) e o link | «só o card com resumo atende + o link da vaga»; «se for possível ter o trecho da descrição eu aceito» |
| AD-11 | decidida | 27/11, Renan | Filtros: região, área, modalidade, período, contrato; card com o máximo de informação; ordem só das mais recentes | «o sistema deve ser simples»; «mantém período e contrato no filtro, o card deve mostrar o máximo possível de informação» |
| AD-12 | decidida | 27/11, Renan | Telegram adiado | «telegram é backlog» |
| AD-13 | decidida | 27/11, Renan | Repositório público no GitHub | Actions sem limite de minutos |
| AD-14 | decidida | 27/11, Renan | Login por link mágico, dois e-mails; `/saude` só do Renan, que também vê a lista | «dentro do site, com meu e-mail liberado»; «pode deixar eu ver a lista também» |
| AD-15 | decidida | 27/11, Renan | Presencial e híbrida só no estado do Rio; remota do Brasil; a região se escolhe no site | «na hora de ver; híbrida segue a presencial»; «Brasil» (28/11) |
| AD-16 | decidida | 28/11, Renan | Dicionário de cargos em `config/cargos.yaml` versionado, e não em tabela | entra no git e se revisa no diff; aprovada em 28/11 |
| AD-17 | decidida | 28/11, Renan | Bruto em `raw_jobs` separado de `jobs`; a vaga é recalculada das brutas e atualizada no lugar | reprocessar sem coletar; mudar dicionário não recria vaga nem muda `id`; aprovada em 28/11 |
| AD-18 | decidida | 28/11, Renan | Repetir 429, 403, 5xx e falha de rede; outro erro encerra só a busca, não a fonte | revisão técnica 1, D3; aprovada em 28/11 |
| AD-19 | decidida | 28/11, Renan | Vaga sem empresa não se junta a vaga de outra fonte | prefere vaga repetida a junção errada (revisão 1, R7); aprovada em 28/11 |
| AD-20 | decidida | desenho inicial, Renan | Campo ausente nunca se estima: «"A combinar" / "Não informado", nunca estimar» | decisão do desenho inicial (§Normalização) |
| AD-21 | recusada | 28/11, Renan | (Proposta técnica: cada fonte em job próprio do Actions.) Fica um job só: as fontes em sequência, cada passagem isolada, e a normalização no fim mesmo se alguma falhou | o teto de 60 min que motivou a proposta era nosso; o do GitHub é 6 h por job (revisão 3); rever na onda 4 se a duração medida ficar longa |
| AD-22 | decidida | 28/11, Renan | O filtro de região vale só para as não remotas; `Remoto` sai da lista de regiões | evita que Baixada mais Remoto dê zero (revisão 2) |
| AD-23 | decidida | 28/11, Renan | Modalidade não informada conta como não remota para a geografia | aceito pelo Renan em 28/11 |
| AD-24 | decidida | 28/11, Renan | Adzuna com 1 página por termo e só escopo `rj` (caiu com a AD-26); fonte sem ordem por data lê até o teto, sem parar por conhecidas | cota estimada da Adzuna; vagas novas abaixo das conhecidas em fonte ordenada por relevância |
| AD-25 | decidida | 28/11, Renan | Vaga de busca `remoto_br` feita pelo filtro de remoto da própria fonte conta como remota quando título e texto não dizem a modalidade | sem isso, as remotas do LinkedIn (`f_WT=2`), que raramente dizem «remoto» no título, seriam descartadas como presenciais fora do RJ (revisão 3) |
| AD-26 | decidida | 29/11, Renan | A Adzuna sai do projeto; a Jooble entra na onda 2 no lugar dela, com 1 página por termo e só escopo `rj`, dentro do limite de 100 pedidos por dia | «Adzuna não tem plano free precisamos de outra opção» (AD-02: infraestrutura gratuita); a Jooble mandou a chave com «limite padrão de 100 solicitações por dia» |
| AD-27 | decidida | 30/11, Renan | Botão Copiar em cada card: copia o texto da vaga para colar na IA da usuária (SP-05 §5.1); e o visual aprovado (violeta, logo do Lavra) | proposta técnica na prancheta visual, aprovada: «pode aplicar no site com o botão copiar» |
| AD-28 | decidida | 30/11, Renan | A usuária entra na equipe do projeto no Supabase, e o link mágico dela sai pelo e-mail padrão, sem SMTP próprio | «vamos colocá-la como membro da equipe»; a equipe técnica recomendou o Gmail porque ela passa a ver o painel; limite de 2 e-mails por hora para o projeto |
| AD-29 | decidida | 30/11, Renan | Login com e-mail e senha no lugar do link mágico (a parte do login da AD-14 cai); as senhas são definidas pelo Renan, os dois usuários seguem criados à mão e o cadastro aberto segue desligado | o link mágico falhou para a usuária mesmo depois dos consertos: «não funcionou, melhor um login comum com usuário e senha simples» |
| AD-30 | decidida | 01/12, Renan | O Supabase (`pg_cron` mais `pg_net`) dispara a coleta às 06:17 pela API do GitHub; o `schedule` do GitHub fica de reserva | o `schedule` do GitHub atrasou horas e pulou horários em 30/11 e 01/12; o Renan perguntou «como ajustar?» e aprovou o disparo pelo banco, mandando o token |
| AD-31 | decidida | 01/12, Renan | LinkedIn com `REMOTO_POR_FILTRO = False` e só o escopo `rj`; vaga do LinkedIn só é remota se o título ou o texto disserem | a Milena viu vagas «remotas» que não eram: 603 das 934 remotas vinham só do filtro `f_WT=2`, que o endpoint de convidado ignora (porteiro em São Luís, vendedor em Betim), nenhuma do RJ; o Renan aprovou a correção |
| AD-32 | decidida | 01/12, Renan | Passo `descricoes`: a rodada abre a página de cada vaga do LinkedIn e do InfoJobs uma vez e guarda a descrição em `payload.detalhe`, até `detalhes_max` por rodada | depois da AD-31, 526 das 541 vagas do LinkedIn ficaram «modalidade não informada» porque a listagem não traz descrição; a Milena viu «Modelo: Híbrido» na página; o Renan pediu para o LinkedIn e o InfoJobs |
| AD-33 | decidida | 31/12, Renan | O horário de reserva roda de novo só as fontes sem passagem `ok` no dia; o LinkedIn bloqueado de manhã volta a tentar horas depois | «resolver o problema do linkedin». O LinkedIn recusou com 429 em 15 das 30 rodadas das 06:17 desde 02/12, quase sempre já no primeiro pedido; nos outros dias a passagem foi inteira com o mesmo intervalo. Aumentar o intervalo não muda isso; esperar horas respeita a recusa. A regra antiga pulava a reserva inteira quando qualquer fonte tinha dado certo |
| AD-34 | decidida | 31/12, Renan | Limpeza automática no fim da rodada: vaga que nenhuma fonte mostra há 15 dias sai do banco; passagens, 180 dias | «limpeza automática das vagas mais antigas»; «vagas não vistas há 15 dias pode limpar já» (a proposta era 90); o prazo se muda em `config/buscas.yaml` |

## 7. Requisitos não funcionais

| Requisito | Meta | Onde se mede |
|---|---|---|
| Duração da rodada | até 4 h (`timeout-minutes: 240` no passo `fontes`, 300 no job; o GitHub corta em 6 h) | `collector_runs`: do primeiro `started_at` ao último `finished_at` do `batch_id` |
| Banco | até 400 MB de 500 MB | `/saude` |
| Tempo da lista no site | até 2 s com filtros, em 4G | medida manual na onda 3 |

## 8. Riscos de plataforma

| Risco | Fato | Mitigação |
|---|---|---|
| O GitHub desliga o cron | «In a public repository, scheduled workflows are automatically disabled when no repository activity has occurred in 60 days» (docs.github.com, conferido 27/11) | `/saude` vermelha sem passagem em 36 h (SP-05 CQ-SP05-11); reativar à mão |
| O Supabase pausa o projeto | «Free projects are paused after 1 week of inactivity» (supabase.com/pricing, conferido 27/11) | a rodada diária grava no banco; se isso conta como atividade está em [EM ABERTO: EA-11] |
| O cron atrasa | o GitHub avisa que o `schedule` atrasa em carga alta e no início de cada hora | agendar no minuto 17 [EM ABERTO: EA-08] |

## 9. Cláusulas

- **CQ-04-01** O site NÃO DEVE escrever em nenhuma tabela.
- **CQ-04-02** Nenhum módulo de `collector/` DEVE importar de `web/`, nem o contrário.
- **CQ-04-03** Um módulo de fonte NÃO DEVE importar outro módulo de fonte.

## 10. Pendências

EA-08, EA-11 (DOC-09).

## 11. Índice das cláusulas

CQ-04-01, CQ-04-02, CQ-04-03.
