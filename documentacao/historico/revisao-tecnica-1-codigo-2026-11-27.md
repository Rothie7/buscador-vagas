# Revisão técnica 1: código da etapa 1 e desenho (27/11/2026)

Resumo do relatório do revisor (revisão técnica), feito só de leitura sobre o código escrito antes das specs. Os itens foram conferidos pela equipe técnica contra o código e tomados como reais. Este arquivo existe para as remissões «D1 a D9» e «R1 a R8 da revisão técnica» dos documentos.

## Defeitos no código (D)

| Id | Defeito | Onde virou regra |
|---|---|---|
| D1 | O contrato não permitia buscar o detalhe só das vagas novas, e a listagem sobrescrevia o payload com detalhe | AD-10 (sem descrição completa); SP-01 §5 |
| D2 | `Retry-After` sem teto | SP-01 H4, CQ-SP01-13 |
| D3 | Um pedido ruim (timeout, 404, 400) tirava a fonte inteira da rodada | SP-01 CQ-SP01-05, H3 a H7; AD-18 |
| D4 | A parada incremental contava como conhecida a vaga gravada por outra busca da mesma rodada | SP-01 CQ-SP01-04 |
| D5 | Sem teto de páginas por busca | SP-01 CQ-SP01-02 |
| D6 | Fonte ligada sem coletor deixava a rodada verde e vazia | SP-01 CQ-SP01-10 |
| D7 | O `.env` não era lido | SP-01 CQ-SP01-11 |
| D8 | Falha do banco fora do `try` | SP-01 CQ-SP01-08 |
| D9 | Teste preso ao termo de exemplo do YAML real | SP-03 CQ-SP03-09 (dicionário de teste) |

## Riscos no desenho (R)

| Id | Risco | Destino |
|---|---|---|
| R1 | Telegram inundado ao ligar fonte nova | Telegram adiado (AD-12) |
| R2 | Reprocessar recriaria vagas | AD-17; SP-03 CQ-SP03-01 |
| R3 | Cota da Adzuna | AD-07; Adzuna com 1 página por termo |
| R4 | JobSpy fora do contrato | EA-13 |
| R5 | E-mail padrão do Supabase não entrega à usuária | EA-03 (conferido) |
| R6 | Minutos do Actions | repositório público (AD-13) |
| R7 | Agregador sem empresa duplica ou junta errado | AD-19 |
| R8 | Banco de 500 MB | DOC-05 §4; `/saude` |
