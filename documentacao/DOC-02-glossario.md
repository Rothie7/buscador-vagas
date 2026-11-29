# DOC-02 - Glossário
Projeto: buscador-vagas
Versão: 1.0 (aprovada)
Data: 2026-11-28
Papel: um conceito, um nome; fonte única do vocabulário dos documentos, do código e do site.
Consumidores: quem escreve qualquer documento do conjunto e quem nomeia no código.
Histórico: v0.1 (2026-11-27, Renan): primeira versão. v0.2 (2026-11-28, Renan): proibidos que o conjunto usava saíram da coluna; entram escopo da busca, cargo canônico, descarte, reprocessamento, exemplo gravado, `Extracted` e trecho; rodada passa a ser uma execução do workflow, com uma passagem por fonte. v1.0 (2026-11-29, Renan): aprovada sem mudança de conteúdo.
Aprovação: Renan, 2026-11-29 («documentação aprovada»).
Deriva de: DOC-01; revisão técnica 2 (`historico/revisao-tecnica-2-documentacao-2026-11-28.md`, item 8).
Regido por: `CEREBRO\metodos\PADRAO-ouro.md`.

## 1. Regras de uso

- Em texto normativo, somente o termo canônico DEVE ser usado; os sinônimos da coluna «Proibidos» são PROIBIDOS em texto normativo.
- Termo novo DEVE entrar aqui antes de aparecer em qualquer outro documento.
- Conflito entre este glossário e qualquer outro texto: o glossário vence.

## 2. Coleta

| Termo | Definição | Nome em código | Proibidos |
|---|---|---|---|
| Fonte | Site ou API de onde as vagas vêm (Gupy, Adzuna...) | `source` | portal, site de vagas |
| Coletor | Módulo de uma fonte que busca as vagas e as devolve brutas | `Collector` | scraper, robô |
| Coleta | O trabalho de buscar vagas nas fontes, como assunto (SP-01) | `collector/` | raspagem |
| Termo de busca | Expressão enviada à fonte, ligada a uma área do catálogo | `term` | palavra-chave (reservada para R1 de SP-03) |
| Catálogo de termos | Os termos de busca agrupados por área, em `config/buscas.yaml` | `catalog` | lista de cargos |
| Escopo da busca | Onde a busca procura: `rj` (vagas no estado do Rio) ou `remoto_br` (vagas remotas no Brasil) | `scope` | localidade da busca |
| Busca | Um termo de busca, num escopo, numa fonte | `SearchQuery` | consulta, query |
| Rodada | Uma execução agendada ou manual do workflow `coletar`: as passagens das fontes e depois a normalização | `batch_id` | lote, execução |
| Passagem da fonte | O trecho da rodada que roda uma fonte, com uma linha em `collector_runs` | `source run` | rodada da fonte |
| Página | Um pedido à fonte que devolve um conjunto de vagas | `page` | requisição |
| Vaga bruta | O que a fonte entregou sobre uma vaga, sem interpretar | `RawJob` / `raw_jobs` | vaga crua |
| Vaga conhecida | Vaga bruta cuja `(source, source_job_id)` já existia antes do início da passagem da fonte em curso | `known` | vaga repetida |
| Exemplo gravado | Resposta real de uma fonte, anonimizada, guardada em `collector/tests/exemplos/<fonte>/` para os testes | `fixture` | mock |
| Campos extraídos | O que o `extract` de uma fonte lê do payload, ainda sem normalizar | `Extracted` | dados parseados |

## 3. Classificação

| Termo | Definição | Nome em código | Proibidos |
|---|---|---|---|
| Vaga | A vaga normalizada e deduplicada, que o site mostra | `jobs` | anúncio, oportunidade |
| Normalização | Aplicar as regras R1 a R8 de SP-03 a uma vaga bruta | `normalize` | parsing, tratamento |
| Reprocessamento | Normalizar de novo todas as vagas brutas, sem buscar nas fontes | `reprocess` | recarga |
| Descarte | Vaga bruta que não vira vaga, com o motivo em `discard_reason` | `discarded` | vaga ignorada |
| Área | Uma das 19 áreas fixas de `config/areas.yaml` | `area` | setor |
| Categoria da fonte | A classificação que a própria fonte dá à vaga (a Adzuna dá `category.label`) | `source_category` | área da fonte |
| Regra da área | Qual regra de R1 decidiu a área | `area_rule` | origem da área |
| Cargo canônico | O nome único de um cargo em `config/cargos.yaml`, ao qual os sinônimos levam | `role_canonical` | cargo normalizado |
| Região | Uma das regiões do estado do Rio de `config/regioes-rj.yaml`, ou `Remoto`, ou `Não identificada` | `region` | zona |
| Modalidade | `remoto`, `hibrido`, `presencial` ou `nao_informada` | `work_mode` | regime, formato |
| Contrato | Tipo de vínculo de trabalho, da lista fechada de DOC-03 | `contract` | regime de contratação |
| Senioridade | Grau de experiência pedido pelo cargo, da lista fechada de DOC-03 | `seniority` | nível |
| Precisão da data | Quão confiável é a data de publicação | `date_precision` | qualidade da data |
| Valor de reserva | O valor que o campo recebe quando nenhuma regra decide | `fallback` | default |
| Chave de deduplicação | `sha1` de cargo, empresa e cidade normalizados | `dedup_key` | hash da vaga |
| Trecho | Até 300 caracteres do texto da vaga que a fonte já entrega na listagem | `snippet` | resumo, descrição |

## 4. Site e operação

| Termo | Definição | Nome em código | Proibidos |
|---|---|---|---|
| Card | O bloco da lista que resume uma vaga | `JobCard` | cartão, item |
| Link da vaga | O endereço do anúncio no site de origem | `url` | link externo |
| Lista de acesso | Os e-mails que podem entrar no site | `ALLOWED_EMAILS` | whitelist |
| Mantenedor | O e-mail que vê a página de saúde | `MAINTAINER_EMAIL` | admin |
| Página de saúde | A página `/saude`, só do mantenedor | `/saude` | painel, dashboard |

## 5. Parâmetros com unidade

| Parâmetro | Unidade | Onde |
|---|---|---|
| `intervalo_s` | segundos | `config/buscas.yaml`, por fonte |
| `a_cada_dias` | dias | `config/buscas.yaml`, por fonte |
| `max_paginas` | páginas por busca | `config/buscas.yaml`, por fonte |
| `parar_por_conhecidas` | sim ou não | `config/buscas.yaml`, por fonte |
| `parar_apos_conhecidas` | vagas seguidas | `config/buscas.yaml`, `coleta` |
| `retry_after_max_s` | segundos | `config/buscas.yaml`, `coleta` |
| `timeout_s` | segundos | `config/buscas.yaml`, `coleta` |
