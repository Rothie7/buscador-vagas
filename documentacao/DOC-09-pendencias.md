# DOC-09 - Pendências
Projeto: buscador-vagas
Versão: 0.9 (viva)
Data: 2026-11-28
Papel: toda lacuna real, com dono e o que ela bloqueia, para que nenhuma vire valor inventado.
Consumidores: o Renan, que responde; quem codifica, que não pode supor.
Histórico: v0.1 (2026-11-27, Renan): primeira versão. v0.2 (2026-11-28, Renan): EA-10 com o escopo da busca; regras citadas com a spec; fechadas as decisões de 28/11 que eram pendência implícita. v0.3 (2026-11-28, Renan): EF-07 e EF-08, as duas decisões pedidas depois da revisão técnica 3. v0.4 (2026-11-29): EA-01 fechada (EF-09); EA-15 nova. v0.5 (2026-11-29): EA-15 fechada (EF-11). v0.8 (2026-11-30, Renan): EA-03 fechada (EF-13). v0.9 (2026-12-31, Renan): EA-09 fechada (EF-14).
Aprovação: não se aplica (lista viva).
Deriva de: DOC-01 a DOC-08; SP-01 a SP-05.
Regido por: `CEREBRO\metodos\PADRAO-ouro.md`.

Toda lacuna vive aqui E no ponto exato do documento que ela afeta, com o mesmo id.

## 1. Abertas

| Id | O que falta | Dono | Bloqueia | Até fechar | Proposta |
|---|---|---|---|---|---|
| EA-02 | Acesso da Jooble às vagas do Brasil: a chave recebida em 29/11 é do índice internacional («vendedor» no Brasil: 0 vagas; «sales» no Brazil: 17) e `br.jooble.org/api/` responde 403 | Renan (responder ao e-mail da Jooble) | DOC-08 T2.3 | Jooble desligada | perguntar à Jooble como acessar o índice brasileiro |
| EA-04 | A divisão das regiões do estado do Rio e o arquivo `config/regioes-rj.yaml` | Renan e a usuária | SP-03 R7; filtro de região de SP-05 | toda vaga do RJ fica `Não identificada` | ver o detalhe abaixo da tabela |
| EA-05 | O catálogo de termos por área | Renan e a usuária | `config/buscas.yaml` final (não bloqueia código) | catálogo proposto de 45 termos | revisar a proposta da conversa de 27/11 |
| EA-06 | A lista de contratos | Renan | DOC-03 §3.3; SP-03 R4 | a lista de DOC-03 §3.3 | a de DOC-03 §3.3 |
| EA-07 | Checagem diária de links mortos: fica adiada? | Renan | nada no MVP | adiada | adiar: o período do site vai até 30 dias |
| EA-08 | Horário da rodada diária | Renan | `coletar.yml` | 06:17 de Brasília | 06:17 (fora da hora cheia) |
| EA-10 | Vaga não remota de busca `rj` sem cidade reconhecida | Renan | SP-03 R7 regra 6 | entra como `Não identificada` | manter: a busca `rj` pediu vagas do estado do Rio |
| EA-11 | Se a gravação diária conta como atividade para o Supabase não pausar o projeto gratuito | equipe técnica | nada; risco de operação | DOC-07 §4 | observar nas 2 primeiras semanas da onda 1 |
| EA-13 | Se o JobSpy cabe no contrato de SP-01 (devolve tudo de uma vez, cliente HTTP próprio) | equipe técnica | onda 4 (Indeed) | Indeed sem coletor | conferir na onda 4; alternativa: pedido direto |
| EA-16 | Quando a busca roda: o Renan prefere só um botão no site («1 única busca entregou umas mil vagas, isso dá para divulgar a semana inteira»); espera a resposta da Milena | Renan e a usuária | AD-07, DOC-07 §2, SP-05 | todo dia às 06:17, automática (como hoje) | botão no site que pede ao GitHub a rodada |

**Detalhe da EA-04.** Proposta: as 8 regiões de governo do estado (Metropolitana, Noroeste, Norte, Serrana, Baixadas Litorâneas, Médio Paraíba, Centro-Sul, Costa Verde), com a Metropolitana dividida em Capital, Baixada Fluminense e Leste Metropolitano. A lista de municípios de cada região DEVE sair da fonte oficial, nunca escrita de memória.

## 2. Fechadas

| Id | O que faltava | Resposta | Efeito |
|---|---|---|---|
| EF-01 | `Remoto` no filtro de região | sai; a região filtra só as não remotas (Renan, 28/11) | AD-22; SP-05 CQ-SP05-03 |
| EF-02 | Modalidade não informada na geografia | conta como não remota (Renan, 28/11) | AD-23; SP-03 R7 |
| EF-03 | Remota de onde | do Brasil (Renan, 28/11) | AD-15; escopo `remoto_br` |
| EF-04 | Trecho no card | sim, quando a fonte o traz sem pedido extra (Renan, 28/11) | AD-10; SP-02 CQ-SP02-06 |
| EF-05 | AD-16 a AD-19 | aprovadas (Renan, 28/11) | DOC-04 |
| EF-06 | Cota da Adzuna e fontes sem ordem por data | 1 página por termo; sem parar por conhecidas (Renan, 28/11) | AD-24 |
| EF-07 | Cada fonte em job próprio (proposta técnica) | recusada: um job só, fontes em sequência, cada uma isolada (Renan, 28/11) | AD-21; SP-01 §4; DOC-07 §2 |
| EF-14 | Retenção (era a EA-09) | vaga não vista há 15 dias e passagem com mais de 180 saem (Renan, 31/12) | AD-34; DOC-05 §4 |
| EF-13 | SMTP próprio para o link mágico da usuária (era a EA-03) | a usuária entrou na equipe do projeto no Supabase, e o e-mail padrão passa a entregar para ela (Renan, 30/11; AD-28); o Gmail com senha de app fica como saída se o limite de 2 por hora incomodar | DOC-06 §3 |
| EF-12 | Como coletar a Sólides (era a EA-14; o MCP do desenho) | pelo portal público `vagas.solides.com.br/vagas/{termo}/RJ`, que traz a lista na página (equipe técnica, 29/11) | SP-02 §3 e §4.1 |
| EF-11 | Vaga de banco de talentos entra na lista? (era a EA-15) | não: «banco de talentos fora» (Renan, 29/11) | descarte `banco_de_talentos` (SP-03 §5; DOC-05 §2.2) |
| EF-10 | Como a Adzuna busca remotas (era a EA-12) | sem efeito: a Adzuna saiu (Renan, 29/11) | AD-26 |
| EF-09 | O endpoint público da Gupy (o do desenho dava 404) | `GET portal.gupy.io/api/job-search/jobs`, achado no código da página de busca em 29/11 (equipe técnica, T2.1) | SP-02 §3 e §4 |
| EF-08 | Vaga remota achada pelo filtro da fonte sem «remoto» no texto | conta como remota (Renan, 28/11), só em fonte cujo filtro funciona; o LinkedIn não (01/12) | AD-25; AD-31; SP-02 CQ-SP02-07; SP-03 R3 |
