# DOC-08 - Plano de entrega e aceite
Projeto: buscador-vagas
Versão: 1.2 (aprovada)
Data: 2026-11-28
Papel: a ordem de entrega por dependência, o critério de saída de cada onda e a matriz cláusula, onda e teste.
Consumidores: o Renan, que aceita cada onda; quem pega a próxima task.
Histórico: v0.1 (2026-11-27, Renan): primeira versão, no lugar das 7 etapas do desenho inicial. v0.2 (2026-11-28, Renan): toda cláusula com task; critério de saída nas ondas 0 e 5; aceite citando cláusulas; fonte de teste da onda 1 definida; CQ-04-01 na onda 3. v0.3 (2026-11-28, Renan): cláusulas novas da revisão técnica 3 nas tasks e na matriz (CQ-05-08, 09; CQ-06-05; CQ-SP01-15; CQ-SP02-07; CQ-SP04-07; CQ-SP05-13). v1.0 (2026-11-29, Renan): aprovada sem mudança de conteúdo. v1.1 (2026-11-29, na T2.4): onda 2 com Gupy e Jooble (AD-26); risco da EA-02 no lugar do da EA-01. v1.2 (2026-12-31, Renan): onda 5 antecipada (AD-34); CQ-07-06 na matriz.
Aprovação: Renan, 2026-11-29 («documentação aprovada»).
Deriva de: desenho inicial (`historico/desenho-inicial-2026-11-27.md`, §Plano de implementação); DOC-01; SP-01 a SP-05; revisão técnica 2, item 11.
Regido por: `CEREBRO\metodos\PADRAO-ouro.md`; `CEREBRO\metodos\METODO-testes.md`.

## 1. Regras do plano

- Sem calendário: a ordem é por dependência.
- Nenhuma task da onda N+1 começa antes do critério de saída da onda N.
- Documentação antes de código: nenhuma linha de código de uma onda antes de as specs que ela usa estarem aprovadas (Renan, 27/11: «escrever documentação e specs do projeto antes de código»).
- Task pronta: o código cumpre as cláusulas citadas, os testes delas estão verdes, a sabotagem citada fica vermelha, e o artefato, o roadmap e o vault foram atualizados (as regras de trabalho do projeto, «Ao fechar cada tarefa»).

## 2. Ondas

| Onda | Marco em uma linha | Depende de |
|---|---|---|
| 0 | Documentação e specs aprovadas pelo Renan | nada |
| 1 | Uma rodada manual no Actions, com a fonte de teste, grava `raw_jobs` e `collector_runs` no Supabase real | onda 0; Supabase |
| 2 | Gupy e Jooble gravam vagas normalizadas e deduplicadas em `jobs` (AD-26) | onda 1; EA-04; EA-02 (Jooble no Brasil) |
| 3 | A usuária entra pelo link mágico e filtra as vagas; o Renan vê a saúde | onda 2; AD-28 (a usuária na equipe do Supabase) |
| 4 | Indeed e Catho (InfoJobs, Sólides e LinkedIn foram adiantados para a onda 3 pelo Renan em 29/11) | onda 3; EA-13; EA-14 |
| 5 | Retenção automática | onda 4; EA-09 |

**Fonte de teste.** Coletor `teste` em `collector/sources/teste.py`, que devolve 3 vagas fixas sem rede; ligado só por entrada do `workflow_dispatch`. Depois do aceite da onda 1, suas linhas são apagadas (`delete from raw_jobs where source = 'teste'` e o mesmo em `collector_runs`).

## 3. Tasks

| Task | Onda | Entrega | Cláusulas | Pronto quando | Depende de |
|---|---|---|---|---|---|
| T0.1 | 0 | Este conjunto de documentos | todas | o Renan aprova a v1.0 | |
| T1.1 | 1 | Ajustar `models.py`, `config.py`, `run.py`, `http.py`, `store.py` à SP-01 | CQ-SP01-01 a 15; CQ-03-03, CQ-03-04 | exemplos de SP-01 §4.2, §4.3, §6.1 em teste e verdes; sabotagens de SP-01 §8 vermelhas | T0.1 |
| T1.2 | 1 | Reescrever `001_inicial.sql` pelo DDL de DOC-05 | CQ-05-01 a 06, 08 a 10; CQ-03-01, CQ-03-02 | migração aplicada; os casos de DOC-05 §3 conferidos em teste de integração | T0.1; Supabase |
| T1.3 | 1 | `coletar.yml`, fonte de teste, busca de segredos em `testes.yml` | CQ-07-01, CQ-07-02; CQ-06-01, CQ-06-05 | aceite da onda 1 | T1.1, T1.2 |
| T1.4 | 1 | Teste de arquitetura: imports entre `collector/` e `web/`, entre fontes, e de SDK de IA | CQ-04-02, CQ-04-03; CQ-01-01 | o teste falha com um import proibido de propósito | T1.1 |
| T2.1 | 2 | Redescobrir o endpoint da Gupy e gravar exemplo anonimizado | CQ-SP02-03 a 05 | EA-01 fechada | T1.3 |
| T2.2 | 2 | Coletor e `extract` da Gupy | CQ-SP02-01 a 07 | teste com o exemplo gravado verde | T2.1 |
| T2.3 | 2 | Coletor e `extract` da Jooble | CQ-SP02-01 a 07 | idem | T1.3; chave |
| T2.4 | 2 | Normalização R1 a R8, descartes, dicionário de teste, arquivos de `config/` | CQ-SP03-01 a 09; CQ-01-02 | tabelas de SP-03 em teste e verdes; sabotagens de SP-03 §6 vermelhas | T1.1; EA-04 para `regioes-rj.yaml` |
| T2.5 | 2 | Gravação da vaga e deduplicação | CQ-SP04-01 a 07; CQ-01-04 | tabela de SP-04 §5 em teste verde; sabotagens de SP-04 §7 vermelhas | T2.4 |
| T3.1 | 3 | Next.js, login e `middleware.ts` | CQ-06-02 a 04; CQ-SP05-01, 02, 10; CQ-04-01 | os dois e-mails entram; um terceiro não vê dado; o site não tem nenhum `insert`, `update` ou `delete` | T2.5; EA-03 |
| T3.2 | 3 | Lista, filtros e card | CQ-SP05-03 a 09; CQ-01-03 | aceite da onda 3 | T3.1 |
| T3.3 | 3 | Saúde | CQ-SP05-10 a 13 | as quatro cores, a faixa de 36 h e a da classificação parada conferidas com linhas de teste | T3.1 |
| T4.n | 4 | Um coletor por fonte | CQ-SP02-01 a 07 | exemplo gravado e teste verde | T3.3 |
| T5.1 | 5 | Retenção | CQ-05-07 | aceite da onda 5 | EA-09 |

CQ-01-05 (nada fora do escopo) é conferida na revisão de cada task pelo Renan, contra DOC-01 §6.

## 4. Aceite

| Onda | Critério | Cláusulas | Tipo |
|---|---|---|---|
| 0 | O Renan aprova o conjunto; nenhum achado de coerência aberto no último parecer de revisão | todas | aceite humano: o Renan, uma leitura |
| 1 | `coletar` rodado à mão com a fonte de teste: linha `ok` da fonte `teste` com `jobs_new = 3` em `collector_runs`, e 3 linhas em `raw_jobs` | CQ-SP01-06, CQ-SP01-14, CQ-07-01 | execução |
| 2 | Uma rodada real com Gupy e Jooble grava vagas em `jobs`, e `select count(*) from jobs where work_mode <> 'remoto' and state is distinct from 'RJ' and region <> 'Não identificada'` dá 0 | CQ-SP03-07, CQ-SP04-05 | execução |
| 3 | A usuária, no celular dela, entra pelo link e acha vagas da Baixada e remotas de Marketing dos últimos 7 dias | CQ-SP05-03, 04, 08 | aceite humano: a usuária, uma sessão, o Renan observa |
| 4 | Cada fonte nova com passagem `ok` em 3 rodadas seguidas | CQ-SP01-06 | execução |
| 5 | Numa rodada de teste, uma vaga bruta com `last_seen_at` de 16 dias é apagada e uma de 14 dias fica | CQ-05-07 | execução |

## 5. Matriz cláusula, onda e teste

| Cláusulas | Onda | Tipo de teste |
|---|---|---|
| CQ-01-01 | 1 | teste de arquitetura (T1.4) |
| CQ-01-02 | 2 | unitário (R6 e reservas) |
| CQ-01-03 | 3 | integração do site (não há rota `/vaga`) |
| CQ-01-04 | 2 | integração (nenhum limite na gravação) |
| CQ-01-05 | todas | aceite humano por task |
| CQ-03-01, 02 | 1 | integração com o banco |
| CQ-03-03, 04 | 1 | unitário e integração |
| CQ-04-01 | 3 | busca no código do site por escrita |
| CQ-04-02, 03 | 1 | teste de arquitetura |
| CQ-05-01 a 06, 08 a 10 | 1 | integração com o banco |
| CQ-05-07 | 5 | integração com o banco |
| CQ-06-01, 05 | 1 | CI e unitário dos padrões |
| CQ-06-02 a 04 | 3 | integração e conferência no painel |
| CQ-07-01 a 06 | 1 (06 na onda 5) | execução do workflow; CQ-07-03 também unitário |
| CQ-SP01-01 a 15 | 1 | unitário, sem rede e sem banco |
| CQ-SP02-01 a 07 | 2 e 4 | unitário sobre exemplo gravado |
| CQ-SP03-01 a 09 | 2 | unitário com as tabelas; CQ-SP03-01 em integração |
| CQ-SP04-01 a 07 | 2 | unitário e integração |
| CQ-SP05-01 a 16 | 3 | integração do Next.js; aceite humano para o card |

## 6. Riscos de sequenciamento

| Risco | Efeito | Saída |
|---|---|---|
| EA-02 (Jooble sem acesso ao Brasil) sem solução | onda 2 só com a Gupy | aceitar a onda 2 só com a Gupy e trazer outra fonte da onda 4 |
| Limite de 2 links por hora do e-mail padrão (AD-28) | o terceiro pedido seguido espera | SMTP próprio (Gmail com senha de app) |
| EA-04 (regiões) sem resposta | R7 sem região | toda vaga do RJ fica `Não identificada` até fechar |

## 7. Pendências

EA-02, EA-04, EA-09, EA-13 (DOC-09).
