# 00 - Índice e roadmap do Buscador de Vagas
Projeto: buscador-vagas
Versão: 0.5
Data: 2026-11-28
Papel: dizer o que cada documento rege, em que ordem se lê, em que estado está, e onde o projeto parou.
Consumidores: o Renan; toda sessão que retoma o projeto.
Histórico: v0.1 (2026-11-27): roadmap inicial com as 7 etapas. v0.2 (2026-11-27, Renan): índice do conjunto escrito antes do código. v0.3 (2026-11-28, Renan): conjunto na v0.2, com os consertos da revisão técnica 2 e as decisões de 28/11. v0.4 (2026-11-28, Renan): conjunto na v0.3, com os consertos da revisão técnica 3, AD-21 recusada e AD-25. v0.5 (2026-11-29, Renan): conjunto aprovado como v1.0; onda 0 fechada.
Aprovação: não se aplica (índice vivo); o conjunto que ele lista foi aprovado pelo Renan em 2026-11-29.
Deriva de: os documentos que lista; `historico/revisao-tecnica-2-documentacao-2026-11-28.md`; `historico/revisao-tecnica-3-documentacao-2026-11-28.md`.
Regido por: `CEREBRO\metodos\PADRAO-ouro.md`.

## RETOMAR AQUI (31/12/2026)

- **31/12:** o Renan confirmou que a usuária já usa o buscador. Limpeza automática no ar: vaga não vista há 15 dias sai (AD-34, EA-09 fechada); a primeira apagou 8.100 brutas e 7.259 vagas, ficaram 5.647. Reserva por fonte (AD-33): os horários do GitHub repetem só a fonte sem passagem `ok` no dia. **O bloqueio do LinkedIn não está resolvido, só ganhou novas tentativas:** 15 recusas em 30 rodadas das 06:17 desde 02/12, e a primeira reserva (execução 53027840916) também foi recusada. Conferir em `collector_runs` se as reservas recuperam; se não, rodar na máquina local.
- **Ondas 0, 1 e 2 fechadas.** Onda 2 aceita só com a Gupy (ok do Renan em 29/11; risco de DOC-08 §6): `coletar` no GitHub (execução 46326787817) leu 116 vagas, gravou 103 em `jobs` e descartou 13 de banco de talentos; a consulta do aceite de DOC-08 §4 deu 0. A Gupy fica ligada e roda todo dia às 06:17.
- **Números da primeira rodada:** 74 presenciais, 14 híbridas, 15 remotas; 88 do RJ com região «Não identificada» (EA-04) e 15 remotas; todas com empresa e trecho, 9 com salário. A normalização levou 90 s para 116 brutas (0,8 s cada, ida e volta ao banco por bruta); medir de novo com o catálogo inteiro (EA-05).
- **Onda 3: site no ar** em https://buscador-vagas-pi.vercel.app (Vercel ligada ao GitHub: cada envio republica). Visual aprovado pelo Renan em 30/11 (violeta, logo do Lavra) e botão Copiar (AD-27). Login do Renan conferido localmente; a Milena entrou na equipe do Supabase (AD-28) e recebe o link pelo e-mail padrão. Em uso pela usuária (Renan, 31/12).
- **Fontes:** Gupy, InfoJobs, Sólides e LinkedIn ligadas (as três últimas adiantadas da onda 4 a pedido do Renan, SP-02 v1.3); catálogo completo de 47 termos. Rodada de 30/11: InfoJobs 1.348 novas, Sólides 816, LinkedIn 836 (sem bloqueio); mais de 2.700 vagas na lista. A classificação leva cerca de 0,8 s por vaga: acelerar (lote por bruta, menos idas ao banco).
- **01/12:** disparo diário pelo Supabase (pg_cron às 06:17, AD-30; o agendamento do GitHub atrasava e fica de reserva); LinkedIn só RJ, o filtro de remoto não vale (AD-31, 603 falsas remotas saíram); passo `descricoes` abre a página das vagas do LinkedIn e do InfoJobs (AD-32), na ordem classificar, descrições, classificar de novo. Acervo lido em 01/12: LinkedIn 541 páginas em 1 h 14 min 56 s (8,3 s cada, 2 erros), InfoJobs 1.671 em 55 min 40 s (2,0 s cada, 48 erros); «não informada» caiu de 526 para 353 no LinkedIn e de 173 para 47 no InfoJobs. Conferir em 02/12 se a rodada das 06:17 veio do Supabase (workflow_dispatch perto de 09:17 UTC) e quanto o passo `descricoes` levou.
- **Pendências do Renan:** EA-16 (botão de busca ou automática, esperando a Milena); EA-02 (Jooble); EA-04 (regiões) com a Milena; apagar os tokens do Supabase e da Vercel quando não precisar mais.

## Princípios

Sem IA; infraestrutura gratuita; fonte isolada; o banco é a única fronteira; campo ausente nunca se estima (DOC-04 §1).

## Os documentos

| Id | Rege | Deriva de | Versão | Estado |
|---|---|---|---|---|
| DOC-01 | Escopo e jornada | desenho inicial, decisões de 27 e 28/11 | 1.1 | aprovado |
| DOC-02 | Glossário | DOC-01 | 1.0 | aprovado |
| DOC-03 | Dicionário de dados e arquivos de configuração | DOC-01, DOC-02 | 1.1 | aprovado |
| DOC-04 | Arquitetura e decisões (AD-01 a AD-34) | DOC-01 | 1.8 | aprovado |
| DOC-05 | Modelo de dados físico (DDL) | DOC-03 | 1.5 | aprovado |
| DOC-06 | Segurança e acesso | DOC-04 | 1.2 | aprovado |
| DOC-07 | Infraestrutura, configuração e operação | DOC-04, SP-01 | 1.5 | aprovado |
| DOC-08 | Plano de entrega e aceite, com a matriz | todos | 1.2 | aprovado |
| DOC-09 | Pendências | todos | 0.9 | viva |
| SP-01 | Coleta: contrato, passagem da fonte, cliente HTTP | DOC-03, DOC-04 | 1.2 | aprovado |
| SP-02 | Fontes e campos extraídos | SP-01 | 1.3 | aprovado |
| SP-03 | Normalização | DOC-03 | 1.2 | aprovado |
| SP-04 | Deduplicação e gravação da vaga | SP-03 | 1.1 | aprovado |
| SP-05 | Interface do site | DOC-03, DOC-06 | 1.2 | aprovado |
| arquitetura.html | O artefato central: | todos | 15 | publicado |

Histórico em `historico/`: o desenho inicial, a cópia que estava no Desktop e os resumos das três revisões técnicas.

## Ordem de leitura

DOC-01, DOC-02 e DOC-03 primeiro, porque os outros usam o escopo, os nomes e os tipos deles. Depois DOC-04, as SP na ordem do dado (coleta, fontes, normalização, deduplicação, site), DOC-05 a DOC-07, e por fim DOC-08 e DOC-09.

## Convenções do conjunto

- Cabeçalho de `PADRAO-ouro.md` §4.1; versão `0.x` em rascunho, `1.0` quando o Renan aprova.
- Cláusula com id estável `CQ-<doc>-<n>`; renumerar é PROIBIDO.
- Passos da passagem em SP-01 são `P1` a `P6`; regras de normalização em SP-03 são `R1` a `R8`; regras de deduplicação em SP-04 são `D1` a `D9`.
- Palavras normativas: DEVE, NÃO DEVE, PODE, PROIBIDO.
- Lacuna: `[EM ABERTO: EA-xx]` no ponto e em DOC-09; pendência fechada vira `EF-xx`.
- Decisão: AD em DOC-04, com a frase do Renan.

## Memória no vault (padrão Lavra)

- Hub: `CEREBRO\projetos\buscador-vagas.md`
- Notas-índice: `CEREBRO\specs\buscador-vagas\`
- Decisões: `CEREBRO\memoria\projetos\project-buscador-vagas.md`
- Ponto de parada: `CEREBRO\memoria\estado\ESTADO-buscador-vagas.md`
