# SP-02 - Fontes
Projeto: buscador-vagas
Versão: 1.5 (aprovada)
Data: 2026-11-28
Papel: especificar, por fonte, como buscar, como ler cada campo e o que se sabe e não se sabe dela.
Consumidores: quem codifica `collector/sources/*.py` e o `extract` que alimenta SP-03.
Histórico: v0.1 (2026-11-27, Renan): primeira versão; endpoint da Gupy do desenho inicial com 404 (EA-01). v0.2 (2026-11-28, Renan): escopos por fonte; fontes sem ordem por data com `parar_por_conhecidas = false`; Adzuna com 1 página e só escopo `rj`; `Extracted` com salário numérico, salário previsto, texto da data relativa e trecho; exemplos gravados anonimizados. v0.3 (2026-11-28, Renan): trecho limpo de HTML e cortado em 297 mais «...» (CQ-SP02-06); `REMOTO_POR_FILTRO` por fonte (CQ-SP02-07, AD-25); revisão técnica 3. v1.0 (2026-11-29, Renan): aprovada sem mudança de conteúdo. v1.1 (2026-11-29, na T2.1): Gupy redescoberta (EF-09): endpoint, escopos, ordem, campos; exemplos gravados em `collector/tests/exemplos/gupy/`. v1.2 (2026-11-29, na T2.4): Adzuna fora e Jooble na onda 2 (AD-26). v1.3 (2026-11-29): InfoJobs, Sólides e LinkedIn adiantados para a onda 3 a pedido do Renan, com endereço, escopos, ordem e campos (§3, §4.1). v1.4 (2026-12-01, Renan): LinkedIn só com escopo `rj` e `REMOTO_POR_FILTRO = False`: o endpoint de convidado ignora o `f_WT=2` e devolveu vagas presenciais do Brasil inteiro (AD-31). v1.5 (2026-12-01, Renan): §4.2, a descrição pela página da vaga no LinkedIn e no InfoJobs (CQ-SP02-08, AD-32).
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
| InfoJobs | 3 (adiantada) | `GET infojobs.com.br/vagas-de-emprego-{termo, espaços como +}-em-rio-janeiro.aspx?campo=griddate&orden=desc&Page={n}` (HTML) | `rj` só (sem filtro de remoto) | por data | o número no link (`__{id}.aspx`) | link da vaga | `js_date` do card (data e hora), `exata` | onda 3 |
| Sólides | 3 (adiantada) | `GET vagas.solides.com.br/vagas/{termo em slug}/RJ?page={n}` (a lista vem no payload da página, `initialData.data`) | `rj` só | `createdAt` decrescente | `id` | `{slug}.vagas.solides.com.br/vaga/{id}` | `createdAt` (dia), `exata` | onda 3 (EF-12) |
| LinkedIn | 3 (adiantada) | endpoint de convidado `linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search` (ver abaixo da tabela) | só `rj`: `location=Rio de Janeiro, Brazil` (`REMOTO_POR_FILTRO = False`; o `f_WT=2` não é respeitado pelo endpoint de convidado, AD-31) | sem ordem garantida | `data-entity-urn` | `linkedin.com/jobs/view/{id}` | `<time datetime>` (dia), `exata` | onda 3; ver abaixo da tabela |

**LinkedIn, detalhe.** Parâmetros `keywords`, `location`, `start` e `f_TPR`; página de 10 vagas (`start` de 10 em 10); `f_TPR=r604800` limita à última semana. O endpoint recusa com 429 depois de poucos pedidos seguidos: intervalo longo entre pedidos e poucas páginas por busca; bloqueado, aparece na saúde e as outras fontes seguem.

## 4. Campos extraídos (`Extracted`)

### 4.1 Fontes da onda 3 (InfoJobs, Sólides, LinkedIn)

Campos que não aparecem aqui vêm `None`; `salary_is_predicted` é `False`; `state_uf` vem da fonte quando ela dá a sigla.

- **Payload das fontes em HTML** (InfoJobs, LinkedIn): o HTML do card, sem alteração (`{"html": ...}`, CQ-03-03); o `extract` lê dele.
- **InfoJobs** (HTML do card): `title` = título do card; `company` = nome da empresa (sem o selo de verificada); `city` e `state_uf` = o texto «Cidade - UF»; `work_mode_hint` = «Presencial», «Híbrido» ou «Home office» do card; `snippet` e `text_for_rules` = título e trecho do card; salário só pelo texto (R6); `published_at` = o `data-value` do elemento `js_date` do card («2026/11/27 04:51:00», hora de Brasília); `url` = `https://www.infojobs.com.br` + o link.
- **Sólides** (`initialData.data[]`): `title`; `company` = `companyName`; `city` = `city.name`; `state_uf` = `state.code`; `work_mode_hint` = `jobType` (`presencial`, `hibrido`, `remoto`), e `homeOffice` verdadeiro conta como `remoto`; `contract_hint` = o `name` do primeiro item de `recruitmentContractType` («CLT», «Jovem Aprendiz», «Temporário»); `salary_min_num` e `salary_max_num` = `salary.initialRange` e `salary.finalRange` quando maiores que zero; `snippet` = None (a descrição vem por referência a um pedaço que a página não entrega inteiro; CQ-SP02-06); `url` = `https://{slug}.vagas.solides.com.br/vaga/{id}` (o `redirectLink` vem sem o domínio); `published_at` = `createdAt`.
- **LinkedIn** (HTML do card): `title`, `company`, `location_text` = «Cidade, UF» (ou «Rio de Janeiro e Região»), de onde saem `city` e `state_uf`; sem trecho (a listagem não traz); `url` = `https://www.linkedin.com/jobs/view/{id}`; `published_at` = `<time datetime>`.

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
- **CQ-SP02-08** O passo `descricoes` DEVE abrir cada vaga bruta ligada do LinkedIn e do InfoJobs no máximo uma vez (com sucesso ou com erro gravado), parar a fonte no bloqueio e nunca impedir o `normalizar` (§4.2, AD-32).
- **CQ-SP02-07** Todo módulo de fonte DEVE declarar `REMOTO_POR_FILTRO`: `True` quando a busca de escopo `remoto_br` usa o filtro de remoto da própria fonte (a Gupy com `workplaceType=remote`) e o filtro foi conferido contra as vagas que ele devolve, `False` quando a fonte não respeita o filtro (o LinkedIn, AD-31), quando usa termo de busca ou a fonte não tem esse escopo. SP-03 R3 usa essa declaração (AD-25).

| `snippet` da fonte | `snippet` gravado |
|---|---|
| `<p>Vaga para <b>assistente</b> &amp; recepção</p>` | `Vaga para assistente & recepção` |
| 350 caracteres de texto com espaços | até 300 caracteres, terminando em «...» |
| `<br/>` | `None` |

### 4.2 Descrição pela página da vaga (AD-32)

A listagem do LinkedIn não traz descrição, e a do InfoJobs traz só um trecho de uns 200 caracteres e não traz a modalidade quando ela não é presencial. Por isso 526 das 541 vagas do LinkedIn e 173 do InfoJobs ficavam com modalidade `nao_informada`. O passo `descricoes` da rodada (DOC-07 CQ-07-05), entre uma classificação e outra, abre a página de cada vaga dessas duas fontes uma vez:

- **Quais vagas:** as brutas ligadas a uma vaga (`job_id` preenchido) e sem a chave `detalhe` no `payload`, das mais novas para as mais velhas, até `detalhes_max` por rodada (`buscas.yaml`). As descartadas não são abertas. O acervo antigo entra aos poucos, nas rodadas seguintes.
- **Endereço:** LinkedIn `linkedin.com/jobs-guest/jobs/api/jobPosting/{id}`; InfoJobs, o `data-href` do card.
- **O que guarda:** `payload.detalhe` = `{"texto": ..., "modalidade": ...}` (LinkedIn só `texto`, o bloco `show-more-less-html__markup`; InfoJobs o texto do painel da vaga e a linha da modalidade do cabeçalho), texto limpo de HTML e cortado em 8.000 caracteres. Ao gravar, `normalized_at` volta a nulo e a vaga é reclassificada no passo `normalizar`.
- **Falha:** 404 ou outra recusa da página grava `{"erro": ...}` e a vaga não é aberta de novo; 429 ou 403 depois das tentativas (H5) para a fonte nesta rodada, e o resto fica para a próxima. Nenhuma falha deste passo impede o `normalizar`.
- **Uso no `extract`:** o texto entra em `text_for_rules` e, no LinkedIn, vira o trecho (`make_snippet`); no InfoJobs a modalidade do cabeçalho entra como `work_mode_hint` quando o card não tem.

## 5. Pendências

EA-02, EA-13, EA-14 (DOC-09).

## 6. Índice das cláusulas

CQ-SP02-01 a CQ-SP02-08.
