# Revisão técnica 2: documentação v0.1 (28/11/2026)

Resumo do parecer do juiz (revisão técnica) sobre o conjunto v0.1, só de leitura. Veredito: aprovável com consertos. Os itens foram conferidos pela equipe técnica e corrigidos na v0.2.

## Consertos obrigatórios e onde foram feitos

| # | Achado | Conserto na v0.2 |
|---|---|---|
| 1 | Três versões de quando a normalização roda; bruto órfão de rodada interrompida nunca normalizado | SP-03 §2 (`normalized_at`), AD-17, DOC-07 §3 |
| 2 | Fronteira SP-03 e SP-04: quem cria `jobs`, junção, reprocessamento | SP-04 §2 (a vaga é recalculada do conjunto das brutas) |
| 3 | `jobs_new` contradizia o 5º exemplo | SP-01 §5 (nova só na inserção) |
| 4 | `a_cada_dias = 1` pulava fonte depois de rodada manual | SP-01 CQ-SP01-09 |
| 5 | Data relativa com deriva e duas definições | SP-03 R8 e DOC-03 §3.2 (`last_seen_at`) |
| 6 | AD-10 contra o payload; exemplos reais com dado de recrutador no repositório público | AD-10; SP-02 CQ-SP02-05; DOC-06 CQ-06-01 |
| 7 | Saúde lia o que o site não podia ler | SP-05 §6; DOC-04 §3; DOC-06 §1 |
| 8 | Localidade fora do contrato; glossário proibia termos usados | SP-01 §3 (`scope`); DOC-02 |
| 9 | R2 tirava liderança do título; fuzzy degenerado; `norm` indefinido; R6 com vários R$ | SP-03 §3, R2, R6 |
| 10 | DOC-03 contra o DDL; esquemas dos YAML; dicionário de teste | DOC-03 §5, §10; DOC-05; SP-03 CQ-SP03-09 |
| 11 | Remissões ao as regras de trabalho do projeto antigo; EA fora do ponto; cláusulas sem task | todos os cabeçalhos; DOC-08 §3 |

## Decisões do Renan pedidas junto (28/11/2026)

- `Remoto` sai do filtro de região: a região filtra só as não remotas.
- Modalidade não informada é tratada como não remota.
- Remota = do Brasil.
- Card com trecho da descrição quando a fonte o traz sem pedido extra.
- AD-16 a AD-19 aprovadas.
- Adzuna com 1 página por termo; fontes sem ordem por data sem parada por conhecidas.
