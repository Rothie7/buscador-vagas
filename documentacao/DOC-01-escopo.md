# DOC-01 - Escopo e jornada
Projeto: buscador-vagas
Versão: 1.1 (aprovada)
Data: 2026-11-28
Papel: declarar o que o Buscador de Vagas é, para quem, o que nunca faz e o que está dentro, fora e adiado, antes de qualquer outra spec.
Consumidores: o Renan, que assina; todos os outros documentos do conjunto.
Histórico: v0.1 (2026-11-27, Renan): primeira versão, com as decisões da conversa de 27/11. v0.2 (2026-11-28, Renan): remota do Brasil; trecho da vaga no card; região filtra só as não remotas. v0.3 (2026-11-28, Renan): J1 sem job por fonte (AD-21 recusada). v1.0 (2026-11-29, Renan): aprovada sem mudança de conteúdo. v1.1 (2026-11-29, na T2.4): a Adzuna saiu das fontes e do ritmo (AD-26).
Aprovação: Renan, 2026-11-29 («documentação aprovada»).
Deriva de: desenho inicial (`historico/desenho-inicial-2026-11-27.md`); nota `CEREBRO\memoria\projetos\project-buscador-vagas.md` (decisões 1 a 14 e as de 28/11).
Regido por: `CEREBRO\metodos\PADRAO-ouro.md`; `CEREBRO\metodos\METODO-testes.md`.

## 1. Escopo

Este documento rege o que o sistema faz e o que ele não faz. Quem codifica lê o §4 (dentro, fora, adiado) antes de qualquer task: o que não está no §4 como dentro NÃO DEVE ser construído.

## 2. O produto em uma frase

Um buscador que, uma vez por dia, junta vagas de emprego de vários sites e as mostra num site privado, filtráveis por região do estado do Rio, área, modalidade, período e contrato, para uma pessoa que escolhe quais vagas divulgar.

## 3. Carta de escopo

| Campo | Valor |
|---|---|
| O que é | Agregador de vagas de emprego com coleta diária automática e um site de consulta com filtros |
| Nome | Buscador de Vagas (`buscador-vagas`) |
| Para quem | A usuária, que divulga vagas de emprego; e o Renan, que mantém o sistema |
| O que a usuária faz com ele | Abre o site, filtra, escolhe de 30 a 40 vagas por dia e as divulga fora do sistema (ela passa a vaga a uma IA que escreve a descrição) |
| Geografia | Vaga presencial, híbrida ou sem modalidade informada: só no estado do Rio de Janeiro. Vaga remota: do Brasil |
| Fontes | Gupy, Sólides, Jooble, Indeed, Catho, InfoJobs, LinkedIn (SP-02) |
| Ritmo | Uma rodada por dia em todas as fontes (AD-07; a Adzuna saiu, AD-26) |
| Modo | Determinístico: regras, dicionários, regex e `rapidfuzz`; nenhum modelo de IA em nenhuma etapa (AD-01) |
| Infraestrutura | Gratuita: GitHub Actions (coleta), Supabase (Postgres e login), Vercel (site) (AD-02) |
| O que nunca faz | Não escreve nem resume texto de vaga; não estima salário nem nenhum outro campo ausente; não guarda candidatura; não tem cadastro de usuário; não envia nada a ninguém (o Telegram está adiado); não busca nem mostra a descrição completa da vaga (só o trecho que a fonte já entrega) |
| Dono | Renan |

## 4. Atores

| Ator | Quem é | O que vê | O que faz |
|---|---|---|---|
| Usuária | A pessoa que divulga vagas | Lista de vagas com filtros | Entra por link mágico, filtra, abre a vaga no site de origem |
| Renan | Dono e mantenedor | Lista de vagas e a página de saúde | Entra por link mágico, confere a saúde das fontes, corrige o que quebrar |
| Coletor | Job do GitHub Actions | Nada | Busca, normaliza, deduplica e grava (SP-01 a SP-04) |

## 5. Jornada

| Passo | Quem | O que acontece | Especificado em |
|---|---|---|---|
| J1 | Coletor | Às 06:17 de Brasília [EM ABERTO: EA-08], cada fonte ligada busca, uma depois da outra e sem que a falha de uma pare as outras, cada termo do catálogo por área, no estado do Rio e em remotas do Brasil | SP-01 §4; SP-02; DOC-07 §2 |
| J2 | Coletor | Cada vaga vira um registro bruto, sem interpretação | SP-01 §5; DOC-03 §5.1 |
| J3 | Coletor | A vaga bruta é normalizada: área, região, modalidade, contrato, salário, senioridade, data | SP-03 |
| J4 | Coletor | Vaga presencial ou híbrida fora do estado do Rio é descartada | SP-03 CQ-SP03-07 |
| J5 | Coletor | A mesma vaga vinda de duas fontes vira uma só | SP-04 |
| J6 | Usuária | Entra no site pelo link mágico | SP-05 §3; DOC-06 §3 |
| J7 | Usuária | Filtra por região, área, modalidade, período e contrato; a lista vem das mais recentes para as mais antigas | SP-05 §4 |
| J8 | Usuária | Toca em Ver vaga e abre o anúncio no site de origem, em nova aba | SP-05 §5 |
| J9 | Renan | Abre `/saude` e vê, por fonte, a última rodada, as vagas lidas e novas e o erro | SP-05 §6 |

## 6. Dentro, fora e adiado

### 6.1 Dentro

| Item | Fonte |
|---|---|
| Coleta diária das fontes (a Adzuna saiu em 29/11, AD-26) | Renan, 27/11 (decisão 9) |
| Busca ampla por área, com um catálogo de termos por área | Renan, 27/11 (decisão 8) |
| Sem teto de vagas: o banco guarda todas e a usuária escolhe no site | Renan, 27/11 |
| Filtros: região do estado do Rio (vale para as não remotas), área, modalidade, período, contrato | Renan, 27/11 e 28/11 |
| Card com o máximo de informação que a vaga trouxer, o trecho da vaga quando a fonte o entrega, e o link | Renan, 27/11 e 28/11 |
| Ordem única: das mais recentes para as mais antigas | Renan, 27/11 |
| Login por link mágico, só para dois e-mails | Renan, 27/11 |
| Página de saúde só para o Renan | Renan, 27/11 |

### 6.2 Fora

| Item | Por quê | Como volta, se voltar |
|---|---|---|
| Página da vaga com descrição completa | A usuária passa a vaga a uma IA que escreve a descrição; o card com o link basta (Renan, 27/11) | Decisão do Renan |
| Filtros de texto, cargo, senioridade, salário e fonte | Sistema simples: só os cinco filtros do §6.1 (Renan, 27/11) | Decisão do Renan |
| Ordenar por salário | «Ordenar por salário é irrelevante» (Renan, 27/11) | Decisão do Renan |
| Acompanhamento de candidaturas (salvar, descartar) | Decisão fixa do desenho inicial | Decisão do Renan |
| Qualquer modelo de IA no sistema | Decisão fixa do desenho inicial | Não volta |

### 6.3 Adiado

| Item | Gatilho para entrar |
|---|---|
| Aviso de vagas novas pelo Telegram | Decisão do Renan («telegram é backlog», 27/11) |
| Checagem diária de links mortos | [EM ABERTO: EA-07] |
| Fontes da fase 2 (Google Vagas, Glassdoor, Vagas.com, Empregos.com.br, InHire, Greenhouse, Lever, Ashby, Quickin, páginas de carreira com JSON-LD) | Onda 4 entregue e decisão do Renan |

## 7. Critério de sucesso

| Medida | Meta | Como se mede |
|---|---|---|
| Vagas novas por dia, somando as fontes, depois do filtro geográfico | 100 ou mais (a usuária divulga de 30 a 40) | `select count(*) from jobs where first_seen_at >= now() - interval '1 day'`, média de 7 dias |
| Rodadas diárias que aconteceram | 7 de 7 por semana | `collector_runs`, uma rodada por dia |
| Fontes com status `ok` na rodada | todas as ligadas, salvo bloqueio declarado | `/saude` |

## 8. Cláusulas

- **CQ-01-01** O sistema NÃO DEVE chamar nenhum modelo de IA em nenhuma etapa.
- **CQ-01-02** Nenhum campo ausente na fonte DEVE ser preenchido por estimativa; o campo fica com o valor de reserva de SP-03.
- **CQ-01-03** O site NÃO DEVE mostrar descrição completa de vaga; mostra no máximo o trecho de até 300 caracteres, e a vaga se lê no site de origem pelo link.
- **CQ-01-04** O banco NÃO DEVE limitar o número de vagas guardadas por dia.
- **CQ-01-05** Toda funcionalidade fora do §6.1 é PROIBIDA de ser construída antes de entrar nele por decisão do Renan.

## 9. Pendências que tocam este documento

EA-07, EA-08 (DOC-09).

## 10. Índice das cláusulas

CQ-01-01, CQ-01-02, CQ-01-03, CQ-01-04, CQ-01-05.
