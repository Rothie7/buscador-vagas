# Revisão técnica 3: documentação v0.2 (28/11/2026)

Resumo do parecer do juiz (revisão técnica) sobre o conjunto v0.2, só de leitura. Veredito: aprovável com consertos. Os 11 consertos da revisão 2 resolvidos ou quase. Os achados foram conferidos pela equipe técnica e corrigidos na v0.3.

## Consertos obrigatórios e onde foram feitos

| # | Achado | Conserto na v0.3 |
|---|---|---|
| N1 | O padrão de telefone da busca de segredos casava com qualquer número de 10 ou 11 dígitos, inclusive o `batch_id` de exemplo de DOC-03 | DOC-06 CQ-06-01 (separador obrigatório) e CQ-06-05 (teste dos padrões) |
| N2 | DOC-03 citava SP-04 D7 como origem de `url`, `published_at` e `sources` | DOC-03 §5.2: SP-04 D9 e §3 |
| N3 | `schema_migrations` criada duas vezes; a `001` falharia | DOC-05 §2 (`if not exists`) e CQ-05-08 |
| N4 | A vaga montada campo a campo misturava fontes: salário mínimo de uma e máximo de outra, que o banco recusa | SP-04 §3 (grupos de campos) e CQ-SP04-07 |
| N5 | AD-21 se apoiava num teto de 60 min que era nosso; o do GitHub é 6 h por job | AD-21 recusada pelo Renan; SP-01 §4, CQ-SP01-15; DOC-07 §2; DOC-04 §7 |
| N6 | CQ-03-04 sem a exceção da data dada pela fonte | DOC-03 CQ-03-04 |
| N10 | Trecho cortado em 300 mais «...» passava de 300; limpeza de HTML não dita | SP-02 CQ-SP02-06 |
| N11 | Falha da classificação invisível na saúde | SP-05 §6 e CQ-SP05-13; DOC-07 §4 |
| N12 | Vaga remota achada pelo filtro da fonte (LinkedIn `f_WT=2`) seria descartada | AD-25 aprovada pelo Renan; SP-02 CQ-SP02-07; SP-03 R3 passo 4 |
| 7 | Como o site lê o tamanho do banco | DOC-05 §2, função `db_size_bytes()`; DOC-06 §4; SP-05 §6 |

## Ficam para as ondas que os usam

N8 (detalhes de R2 e R6), N9 (mapa de período de salário em `palavras.yaml`), N13 (geração da matriz), N14, N15 (custo da AD-24 na onda 4) e resíduos do glossário.

## Decisões do Renan (28/11/2026)

«aprovo as duas propostas»: AD-21 recusada, como a equipe técnica recomendou; AD-25 aprovada.
