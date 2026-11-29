# SP-02 - Fontes
Projeto: buscador-vagas
Versão: 1.2 (aprovada)
Data: 2026-11-28
Papel: especificar, por fonte, como buscar, como ler cada campo e o que se sabe e não se sabe dela.
Consumidores: quem codifica `collector/sources/*.py` e o `extract` que alimenta SP-03.
Histórico: v0.1 (2026-11-27, Renan): primeira versão; endpoint da Gupy do desenho inicial com 404 (EA-01). v0.2 (2026-11-28, Renan): escopos por fonte; fontes sem ordem por data com `parar_por_conhecidas = false`; Adzuna com 1 página e só escopo `rj`; `Extracted` com salário numérico, salário previsto, texto da data relativa e trecho; exemplos gravados anonimizados. v0.3 (2026-11-28, Renan): trecho limpo de HTML e cortado em 297 mais «...» (CQ-SP02-06); `REMOTO_POR_FILTRO` por fonte (CQ-SP02-07, AD-25); revisão técnica 3. v1.0 (2026-11-29, Renan): aprovada sem mudança de conteúdo. v1.1 (2026-11-29, na T2.1): Gupy redescoberta (EF-09): endpoint, escopos, ordem, campos; exemplos gravados em `collector/tests/exemplos/gupy/`. v1.2 (2026-11-29, na T2.4): Adzuna fora e Jooble na onda 2 (AD-26).
Aprovação: Renan, 2026-11-29 («documentação aprovada»).
Deriva de: desenho inicial (`historico/desenho-inicial-2026-11-27.md`, §Fontes do MVP); planilha das 18 fontes; testes de 27/11; revisão técnica 2, itens 6 e 9.
Regido por: SP-01 (o contrato); `CEREBRO\metodos\PADRAO-ouro.md`.

## 1. Escopo

**Faz:** diz, para cada fonte, o pedido, a paginação, os escopos, a ordem e o mapa de campos para SP-03.

**Não faz:** não normaliza (SP-03); não deduplica (SP-04).

## 2. Regras comuns

- **CQ-SP02-01** Fonte que permite ordenar DEVE pedir as mais recentes primeiro e tem `parar_por_conhecidas = true`; fonte que não permite («da fonte» em §3) DEVE ter `parar_por_conhecidas = false` e lê até `max_paginas` em cada busca.
- **CQ-SP02-02** Escopo `rj` DEVE pedir vagas no estado do Rio; escopo `remoto_br` DEVE pedir vagas remotas no Brasil; como cada fonte faz isso está na coluna «Escopos» de §3.
- **CQ-SP02-03** Todo módulo de fonte DEVE ter um teste com um exemplo gravado em `collector/tests/exemplos/<fonte>/`, capturado na primeira chamada de teste; o teste lê só o arquivo (sem rede).
- **CQ-SP02-04** Nome de campo marcado «a confirmar» em §3 ou §4 NÃO DEVE ser usado no código antes de aparecer no exemplo gravado.
- **CQ-SP02-05** O exemplo gravado DEVE ser anonimizado antes de entrar no repositório (público): todo nome, e-mail e telefone de pessoa no payload é trocado por `PESSOA`, `pessoa@exemplo.invalid` e `0000-0000`. A busca de segredos de DOC-06 CQ-06-01 também roda sobre `collector/tests/exemplos/`.

## 3. As fontes

| Fonte | Onda | Como buscar | Escopos | Ordem | Id | Link | Data e precisão | Situação |
|---|---|---|---|---|---|---|---|---|
| Gupy | 2 | `GET portal.gupy.io/api/job-search/jobs` com `jobName`, `limit` (até 100; usamos 100), `offset` (EF-09) | `rj`: `state=Rio de Janeiro`; `remoto_br`: `workplaceType=remote` (`REMOTO_POR_FILTRO = True`) | `sortBy=publishedDate&sortOrder=desc` | `id` | `jobUrl` | `publishedDate`, `exata` | onda 2 |
| Adzuna | fora | sem plano gratuito (AD-26) | | | | | | fora do projeto desde 29/11 |
| Jooble | 2 | `POST jooble.org/api/{chave}` com `keywords`, `location`, `page`; limite de 100 pedidos por dia | `rj`: `location=Rio de Janeiro` [EM ABERTO: EA-02]; sem `remoto_br` (o limite não cabe) | da fonte | `id` | `link` | `updated`, `atualizacao` | chave do índice internacional; falta o acesso ao Brasil (EA-02) |
| Indeed | 4 | JobSpy [EM ABERTO: EA-13] | a confirmar | por data (`hours_old`) | `id` | `job_url` | `date_posted`, `exata` | a fazer |
| Catho | 4 | páginas `catho.com.br/vagas/{termo}/{cidade-uf}/` | `rj`: por cidade; `remoto_br`: a confirmar | da fonte | a confirmar | URL da vaga | a confirmar | a fazer |
| InfoJobs | 4 | páginas de busca | a confirmar | da fonte | a confirmar | URL da vaga | «há N dias», `relativa` | a fazer |
| Sólides | 4 | MCP público `mcp.solides.com.br/ats/candidate` [EM ABERTO: EA-14] | a confirmar | a confirmar | a confirmar | a confirmar | a confirmar | a fazer |
| LinkedIn | 4 | endpoint de convidado `linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords=&location=&start=` | `rj`: `location=Rio de Janeiro`; `remoto_br`: `f_WT=2` (a confirmar) | da fonte | id do card | `linkedin.com/jobs/view/{id}` | `<time datetime>`, `exata` | a fazer; se o IP do GitHub for bloqueado, roda na máquina local |

## 4. Campos extraídos (`Extracted`)

A coluna da Adzuna fica como registro: a fonte saiu (AD-26). O `extract(payload)` de cada fonte lê só o payload e devolve os campos abaixo. Campo que a fonte não tem vem `None`.

| Campo | Tipo | Para quê | Gupy | Adzuna |
|---|---|---|---|---|
| `title` | str | título | `name` | `title` |
| `company` | str ou None | empresa | `careerPageName` | `company.display_name` |
| `city` | str ou None | R7 | `city` (vazio vira None) | último item de `location.area` |
| `state_name` | str ou None | R7, pelo `estados.yaml` | `state` (nome por extenso; vazio vira None) | penúltimo item de `location.area` |
| `state_uf` | str ou None | R7 | None | None |
| `location_text` | str ou None | R7 | `city` e `state` juntos por « / », None se os dois vazios | `location.display_name` |
| `work_mode_hint` | str ou None | R3 | `workplaceType`: `on-site`, `hybrid`, `remote` | None |
| `contract_hint` | str ou None | R4 | `type`: `vacancy_type_effective`, `vacancy_legal_entity`, `vacancy_type_autonomous`, `vacancy_type_talent_pool` e outros | `contract_type` |
| `salary_min_num`, `salary_max_num` | Decimal ou None | R6 | None (a listagem não traz) | `salary_min`, `salary_max` |
| `salary_period_hint` | str ou None | R6 | None | a confirmar no exemplo |
| `salary_is_predicted` | bool | R6 | `False` | `salary_is_predicted == "1"` (a confirmar) |
| `source_category` | str ou None | R1 | None | `category.label` |
| `snippet` | str ou None | card, até 300 caracteres | `description` (a listagem traz a descrição inteira) | `description` |
| `text_for_rules` | str | R3 a R6: título e trecho juntos | `name` + `description` inteira, limpa como o trecho | `title` + `description` |
| `url` | str ou None | link | `jobUrl` | `redirect_url` |
| `published_at` | datetime ou None | R8 | `publishedDate` (ISO 8601 em UTC) | `created` |
| `relative_date_text` | str ou None | R8 | None | None |
| `date_precision` | enum | R8 | `exata` | `exata` |

- **CQ-SP02-06** O `snippet` DEVE vir só do que a fonte já entrega na listagem; NÃO DEVE haver pedido a mais por vaga para obtê-lo (AD-10). Antes de medir, o texto é limpo, nesta ordem: tags HTML removidas (cada tag vira espaço), entidades decodificadas (`html.unescape`), espaços colapsados e pontas aparadas. Texto limpo com mais de 300 caracteres é cortado no último espaço até o caractere 297 e recebe «...», e assim fica com no máximo 300 (o limite do banco, DOC-05 CQ-05-06). Sem espaço até o 297, corta no 297. Texto limpo vazio vira `None`.
- **CQ-SP02-07** Todo módulo de fonte DEVE declarar `REMOTO_POR_FILTRO`: `True` quando a busca de escopo `remoto_br` usa o filtro de remoto da própria fonte (o LinkedIn com `f_WT=2`), `False` quando usa termo de busca ou a fonte não tem esse escopo. SP-03 R3 usa essa declaração (AD-25).

| `snippet` da fonte | `snippet` gravado |
|---|---|
| `<p>Vaga para <b>assistente</b> &amp; recepção</p>` | `Vaga para assistente & recepção` |
| 350 caracteres de texto com espaços | até 300 caracteres, terminando em «...» |
| `<br/>` | `None` |

## 5. Pendências

EA-02, EA-12, EA-13, EA-14, EA-15 (DOC-09).

## 6. Índice das cláusulas

CQ-SP02-01 a CQ-SP02-07.
