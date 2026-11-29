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

- **Onda 0 fechada** (documentação v1.0, aprovada pelo Renan em 29/11).
- **Onda 1:** T1.1, T1.2 e T1.4 prontas. T1.3 escrita e conferida localmente (`coletar.yml`; fonte de teste `collector/sources/teste.py`, só com `--fonte-de-teste`; busca de segredos `collector/segredos.py` no `testes.yml`). Rodada local da fonte de teste: 3 novas, `ok`; linhas apagadas depois. Suíte: 87 verdes, 11 contra o banco real em transação desfeita.
- **Mudanças de documento na onda:** DOC-05 v1.1 (CQ-05-10); SP-01 v1.1 (vaga M neutra); DOC-06 v1.1 (exemplos de CQ-06-05 descritos; sabotagem com 10 dígitos).
- **Falta para o aceite da onda 1:** repositório público no GitHub com o segredo `DATABASE_URL`; primeiro commit; `coletar` à mão com `fonte_de_teste` marcada; conferir 1 linha `ok` com `jobs_new = 3` e 3 linhas em `raw_jobs`; apagar as linhas da fonte de teste.
- **Depende do Renan:** repositório público; chave da Adzuna; pendências dele em DOC-09 (EA-02 a EA-10). Repositório local sem commit.

## Princípios

Sem IA; infraestrutura gratuita; fonte isolada; o banco é a única fronteira; campo ausente nunca se estima (DOC-04 §1).

## Os documentos

| Id | Rege | Deriva de | Versão | Estado |
|---|---|---|---|---|
| DOC-01 | Escopo e jornada | desenho inicial, decisões de 27 e 28/11 | 1.0 | aprovado |
| DOC-02 | Glossário | DOC-01 | 1.0 | aprovado |
| DOC-03 | Dicionário de dados e arquivos de configuração | DOC-01, DOC-02 | 1.0 | aprovado |
| DOC-04 | Arquitetura e decisões (AD-01 a AD-25) | DOC-01 | 1.0 | aprovado |
| DOC-05 | Modelo de dados físico (DDL) | DOC-03 | 1.1 | aprovado |
| DOC-06 | Segurança e acesso | DOC-04 | 1.1 | aprovado |
| DOC-07 | Infraestrutura, configuração e operação | DOC-04, SP-01 | 1.0 | aprovado |
| DOC-08 | Plano de entrega e aceite, com a matriz | todos | 1.0 | aprovado |
| DOC-09 | Pendências | todos | 0.3 | viva |
| SP-01 | Coleta: contrato, passagem da fonte, cliente HTTP | DOC-03, DOC-04 | 1.1 | aprovado |
| SP-02 | Fontes e campos extraídos | SP-01 | 1.0 | aprovado |
| SP-03 | Normalização | DOC-03 | 1.0 | aprovado |
| SP-04 | Deduplicação e gravação da vaga | SP-03 | 1.0 | aprovado |
| SP-05 | Interface do site | DOC-03, DOC-06 | 1.0 | aprovado |
| arquitetura.html | O artefato central: | todos | 7 | publicado |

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
