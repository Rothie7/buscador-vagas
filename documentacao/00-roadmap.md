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

## RETOMAR AQUI (29/11/2026)

- **Ondas 0 e 1 fechadas** (documentação v1.0 aprovada; primeira rodada no Actions gravou no Supabase).
- **Onda 2 em curso:** T2.1 (Gupy redescoberta, EF-09; exemplos em `collector/tests/exemplos/gupy/`), T2.2 (`collector/sources/gupy.py`) e T2.4 (`collector/normalize/`, R1 a R8; dicionário fixo em `collector/tests/dados/`; as 7 sabotagens de SP-03 §6 vermelhas) prontas. Suíte: 167 verdes.
- **Adzuna fora** (AD-26: sem plano gratuito). Jooble no lugar, mas a chave recebida é do índice internacional (EA-02); chave em `.env` e no segredo `JOOBLE_KEY`.
- **Próximo:** T2.5 (SP-04: deduplicação e gravação em `jobs`; `collector/normalize/run.py` para o passo `normalizar`); depois ligar a Gupy em `buscas.yaml` e a primeira rodada real (aceite da onda 2).
- **Depende do Renan:** EA-02 (e-mail à Jooble); EA-15 (banco de talentos); EA-04 e EA-05 com a usuária.

## Princípios

Sem IA; infraestrutura gratuita; fonte isolada; o banco é a única fronteira; campo ausente nunca se estima (DOC-04 §1).

## Os documentos

| Id | Rege | Deriva de | Versão | Estado |
|---|---|---|---|---|
| DOC-01 | Escopo e jornada | desenho inicial, decisões de 27 e 28/11 | 1.1 | aprovado |
| DOC-02 | Glossário | DOC-01 | 1.0 | aprovado |
| DOC-03 | Dicionário de dados e arquivos de configuração | DOC-01, DOC-02 | 1.0 | aprovado |
| DOC-04 | Arquitetura e decisões (AD-01 a AD-26) | DOC-01 | 1.1 | aprovado |
| DOC-05 | Modelo de dados físico (DDL) | DOC-03 | 1.1 | aprovado |
| DOC-06 | Segurança e acesso | DOC-04 | 1.1 | aprovado |
| DOC-07 | Infraestrutura, configuração e operação | DOC-04, SP-01 | 1.1 | aprovado |
| DOC-08 | Plano de entrega e aceite, com a matriz | todos | 1.1 | aprovado |
| DOC-09 | Pendências | todos | 0.3 | viva |
| SP-01 | Coleta: contrato, passagem da fonte, cliente HTTP | DOC-03, DOC-04 | 1.2 | aprovado |
| SP-02 | Fontes e campos extraídos | SP-01 | 1.2 | aprovado |
| SP-03 | Normalização | DOC-03 | 1.1 | aprovado |
| SP-04 | Deduplicação e gravação da vaga | SP-03 | 1.0 | aprovado |
| SP-05 | Interface do site | DOC-03, DOC-06 | 1.0 | aprovado |
| arquitetura.html | O artefato central: | todos | 9 | publicado |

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
