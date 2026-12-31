# DOC-07 - Infraestrutura, configuração e operação
Projeto: buscador-vagas
Versão: 1.5 (aprovada)
Data: 2026-11-28
Papel: ambientes, agendamento, chaves de configuração e o que fazer quando algo falha.
Consumidores: o Renan, que opera; quem escreve os workflows.
Histórico: v0.1 (2026-11-27, Renan): primeira versão. v0.2 (2026-11-28, Renan): `coletar` com um job por fonte e o job `normalizar` depois (AD-21, proposta); chaves `parar_por_conhecidas` e `escopos`; mudança de dicionário vale para todas as vagas só com o reprocessamento. v0.3 (2026-11-28, Renan): AD-21 recusada; `coletar` com um job e dois passos, `fontes` e `normalizar`; falha da classificação na tabela de operação; revisão técnica 3. v1.0 (2026-11-29, Renan): aprovada sem mudança de conteúdo. v1.1 (2026-11-29, na T2.4): chaves sem a Adzuna; Jooble com 1 página e só `rj` (AD-26). v1.2 (2026-11-30, Renan): horários de reserva 07:17 e 10:17, que só coletam se não houve busca em 20 horas (CQ-07-03); o agendamento das 06:17 não disparou em 30/11. v1.3 (2026-12-01, Renan): disparo principal pelo `pg_cron` do Supabase às 06:17 (CQ-07-04, AD-30); o GitHub fica de reserva. v1.4 (2026-12-01, Renan): passo `descricoes` entre `fontes` e `normalizar` (CQ-07-05, AD-32). v1.5 (2026-12-31, Renan): CQ-07-03 por fonte (AD-33); CQ-07-06, a limpeza (AD-34).
Aprovação: Renan, 2026-11-29 («documentação aprovada»).
Deriva de: DOC-04; SP-01; SP-03 §2; documentação do GitHub Actions e do Supabase.
Regido por: `CEREBRO\metodos\PADRAO-ouro.md`.

## 1. Ambientes

| Ambiente | Banco | Para quê |
|---|---|---|
| Local | o mesmo Supabase, via `.env` | migração, rodar uma fonte à mão, plano B do LinkedIn |
| GitHub Actions | o mesmo Supabase, via segredo | a rodada diária e os testes |
| Vercel | o mesmo Supabase, leitura | o site |

Um banco só; não há homologação (projeto pessoal, sem dado de terceiro além dos anúncios).

## 2. Workflows

| Workflow | Quando | Jobs | `timeout-minutes` |
|---|---|---|---|
| `testes.yml` | a cada push e pull request | `pytest`; busca de segredos de DOC-06 CQ-06-01 | 10 |
| `coletar.yml` | `cron` às 06:17, 07:17 e 10:17 de Brasília (`17 9`, `17 10`, `17 13` UTC) [EM ABERTO: EA-08], e à mão (`workflow_dispatch`) | um job, `coletar`, com dois passos: 1) `fontes`: `python -m collector.run --batch $GITHUB_RUN_ID`, todas as fontes em sequência (SP-01 §4), `timeout-minutes: 240`; no agendamento, com `--pular-se-buscou-em 20` (CQ-07-03); 2) `normalizar`: `python -m collector.normalize`, com `if: always()` | 300 no job |

- **CQ-07-01** `coletar.yml` DEVE ter `concurrency` com `cancel-in-progress: false`, para duas rodadas nunca rodarem juntas.
- **CQ-07-05** Depois de `fontes` a rodada DEVE classificar (`normalizar`), abrir as descrições (`python -m collector.descricoes`, SP-02 §4.2) e classificar de novo: o passo `descricoes` só abre vaga bruta já ligada a uma vaga, e assim as novas do dia entram na lista sem esperar as descrições. Os três passos com `if: always()`; `descricoes` com limite de tempo próprio e sem derrubar o `normalizar` final.
- **CQ-07-06** A limpeza (`python -m collector.retencao`, DOC-05 §4) DEVE ser o último passo da rodada, depois do `normalizar` final.
- **CQ-07-04** O disparo principal da rodada DEVE vir do `pg_cron` do Supabase às 06:17 de Brasília (`buscador-coleta-diaria`, DOC-05 §2.4); os três horários do `schedule` do GitHub ficam como reserva, com a regra de CQ-07-03. Se o token do GitHub vencer, o disparo principal para e a faixa de 36 horas da saúde avisa (CQ-SP05-11); o token novo vai para o Vault (`vault.update_secret`).
- **CQ-07-03** Disparo por agendamento (e o manual com `reserva`) DEVE rodar só as fontes sem passagem `ok` nas últimas 20 horas, sem gravar linha para as outras; assim a fonte bloqueada ou com erro de manhã tenta de novo horas depois (AD-33). O disparo manual comum e o do Supabase rodam todas. Os horários de 07:17 e 10:17 são reserva: o `schedule` do GitHub não tem garantia e, em 30/11, não disparou às 06:17.
- **CQ-07-02** O passo `normalizar` DEVE rodar mesmo quando o passo `fontes` falhou ou estourou o tempo (`if: always()`). O teto do passo `fontes` (240) fica abaixo do teto do job (300) para sobrar tempo à normalização; se mesmo assim ela não rodar, as vagas brutas pendentes entram na rodada seguinte (SP-03 §2).

**Por que um job só (AD-21 recusada).** O GitHub corta um job em 6 horas, e repositório público não paga minutos. A rodada com as 8 fontes cabe nisso com folga estimada; a duração real se mede na onda 4 (DOC-04 §7), e só então se revê.

## 3. Chaves de configuração (`config/buscas.yaml`)

| Chave | Padrão | Efeito |
|---|---|---|
| `areas` | o catálogo [EM ABERTO: EA-05] | os termos de busca, por área |
| `fontes.<f>.ligada` | `false` | a fonte roda ou não |
| `fontes.<f>.intervalo_s` | 1.0 | SP-01 H1 |
| `fontes.<f>.a_cada_dias` | 1 | SP-01 CQ-SP01-09 |
| `fontes.<f>.max_paginas` | 5; Jooble 1 (AD-26) | SP-01 CQ-SP01-02 |
| `fontes.<f>.parar_por_conhecidas` | por fonte (SP-02 CQ-SP02-01) | SP-01 P5 |
| `fontes.<f>.escopos` | `[rj, remoto_br]`; Jooble `[rj]` (AD-26) | SP-01 CQ-SP01-03 |
| `coleta.parar_apos_conhecidas` | 20 | SP-01 P5 |
| `coleta.timeout_s` | 30 | SP-01 H2 |
| `coleta.retry_after_max_s` | 60 | SP-01 H4 |
| `retencao.dias` | 90 (mínimo 30) | DOC-05 §4 |
| `retencao.passagens_dias` | 180 (mínimo 30) | DOC-05 §4 |

Mudar um arquivo de `config/` vale, na rodada seguinte, para as vagas brutas pendentes (SP-03 §2); para todas, rodar `python -m collector.reprocess`.

## 4. Operação: situação e ação

| Situação | Onde aparece | Ação |
|---|---|---|
| Vagas brutas esperando classificação há mais de 36 h, ou última classificação há mais de 36 h | `/saude` (SP-05 §6) | Actions, `coletar`, passo `normalizar`: ler o erro; corrigir e rodar `python -m collector.normalize` |
| Fonte vermelha com `erro` | `/saude` | ler `error`; se o site mudou, ajustar o módulo e gravar um exemplo novo |
| Fonte `bloqueado` dois dias seguidos | `/saude` | no LinkedIn, ver se as reservas do dia também falharam (AD-33) e, se sim, rodar na máquina local; nas outras, subir `intervalo_s` |
| Faixa «Nenhuma rodada nas últimas 36 horas» | `/saude` | GitHub, aba Actions, `coletar`: «Enable workflow»; depois «Run workflow» |
| Projeto do Supabase pausado | o site não carrega | painel do Supabase: «Restore project» [EM ABERTO: EA-11] |
| Banco acima de 400 MB | `/saude` | conferir a retenção (DOC-05 §4) |
| Dicionário novo | | `python -m collector.reprocess` |

**Desligamento do cron.** «In a public repository, scheduled workflows are automatically disabled when no repository activity has occurred in 60 days» (docs.github.com, conferido 27/11). Commit no repositório conta como atividade.

## 5. Pendências

EA-05, EA-08, EA-11 (DOC-09).

## 6. Índice das cláusulas

CQ-07-01 a CQ-07-06.
