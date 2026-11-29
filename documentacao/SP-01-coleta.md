# SP-01 - Coleta: contrato, passagem da fonte e cliente HTTP
Projeto: buscador-vagas
Versão: 1.2 (aprovada)
Data: 2026-11-28
Papel: especificar a passagem de cada fonte, o contrato que toda fonte cumpre e o cliente HTTP, de modo que o código e os testes saiam daqui sem pergunta.
Consumidores: quem codifica `collector/run.py`, `models.py`, `http.py`, `config.py`, `store.py`; quem escreve os testes deles; SP-02.
Histórico: v0.1 (2026-11-27, Renan): primeira versão, com os defeitos D1 a D9 da revisão técnica 1. v0.2 (2026-11-28, Renan): uma passagem por fonte em job próprio; escopo da busca no contrato; conhecida medida contra o início da passagem; nova só na inserção; `a_cada_dias` sem pular depois de rodada manual; `parar_por_conhecidas` por fonte; qualquer 5xx se repete. v0.3 (2026-11-28, Renan): AD-21 recusada; as fontes rodam em sequência num processo só, cada passagem isolada (CQ-SP01-15), e `--fonte` fica para a rodada à mão; revisão técnica 3. v1.0 (2026-11-29, Renan): aprovada sem mudança de conteúdo. v1.1 (2026-11-29, na T1.1): §4.2 diz o que a vaga M faz com a contagem (neutra), lacuna achada ao escrever o teste; 7º exemplo. v1.2 (2026-11-29, na T2.4): padrões de configuração sem a Adzuna (AD-26).
Aprovação: Renan, 2026-11-29 («documentação aprovada»).
Deriva de: DOC-01; DOC-03; DOC-04 (AD-06, AD-07, AD-17, AD-18); `historico/revisao-tecnica-1-codigo-2026-11-27.md`; `historico/revisao-tecnica-2-documentacao-2026-11-28.md`, itens 3, 4 e 8.
Regido por: `CEREBRO\metodos\PADRAO-ouro.md`; `CEREBRO\metodos\METODO-testes.md`.

## 1. Escopo

**Faz:** lê a configuração; decide se a fonte roda hoje; roda cada busca do catálogo nos escopos da fonte; grava cada vaga bruta; registra a passagem da fonte.

**Não faz:** não interpreta a vaga (SP-03); não deduplica (SP-04); não busca a descrição completa da vaga (AD-10); não envia nada a ninguém.

## 2. Entradas, saídas e configuração

| Entrada | Origem |
|---|---|
| Catálogo de termos e configuração da fonte | `config/buscas.yaml` (DOC-03 §10) [EM ABERTO: EA-05] |
| `batch_id` e, opcional, o nome de uma fonte | linha de comando: `python -m collector.run --batch <id> [--fonte <nome>]`; sem `--fonte`, a rodada faz todas as fontes (§4) |
| `DATABASE_URL` | variável de ambiente; se ausente, o arquivo `.env` da raiz |

| Saída | Onde |
|---|---|
| Vagas brutas | `raw_jobs` |
| Uma linha da passagem | `collector_runs` |
| Código de saída | 0, salvo P6 |

| Chave | Padrão | Unidade |
|---|---|---|
| `fontes.<f>.intervalo_s` | 1.0 | segundos |
| `fontes.<f>.a_cada_dias` | 1 | dias |
| `fontes.<f>.max_paginas` | 5; Jooble 1 (AD-26) | páginas por busca |
| `fontes.<f>.parar_por_conhecidas` | `true` para fonte que ordena por data; `false` para as outras (SP-02 §3) | sim ou não |
| `fontes.<f>.escopos` | `[rj, remoto_br]`; Jooble `[rj]` (AD-26) | lista |
| `coleta.parar_apos_conhecidas` | 20 | vagas seguidas |
| `coleta.timeout_s` | 30 | segundos |
| `coleta.retry_after_max_s` | 60 | segundos |

## 3. O contrato da fonte

```python
@dataclass(frozen=True)
class SearchQuery:
    term: str          # termo de busca
    area: str          # área do catálogo a que o termo pertence
    scope: str         # 'rj' ou 'remoto_br'
    max_pages: int     # teto de páginas desta busca

class Collector(Protocol):
    source: str
    def collect(self, query: SearchQuery) -> Iterator[RawJob]: ...
    def extract(self, payload: dict) -> Extracted: ...   # SP-02 §4

@dataclass
class RawJob:
    source: str
    source_job_id: str
    payload: dict      # o objeto da fonte, sem alterar
```

- **CQ-SP01-01** `collect` DEVE ser um gerador que devolve as vagas na ordem da fonte, página a página, e NÃO DEVE pedir a página seguinte antes de a passagem consumir a última vaga da página atual.
- **CQ-SP01-02** `collect` NÃO DEVE pedir mais que `query.max_pages` páginas.
- **CQ-SP01-03** Uma busca é um termo num escopo: para cada termo, a passagem faz uma busca por escopo de `fontes.<f>.escopos`, e o teto de páginas e a contagem de conhecidas valem por busca.

## 4. A passagem da fonte, em passos

| # | Passo |
|---|---|
| P1 | Lê a configuração; termo repetido em duas áreas fica só na primeira área em que aparece (ordem do arquivo) |
| P2 | Fonte desligada: sai com 0, sem linha. Ligada sem coletor no registro: grava linha `erro` com `error = "sem coletor"` e sai com 1. Fora do dia (CQ-SP01-09): grava linha `pulada` e sai com 0 |
| P3 | Grava a linha `rodando`; o `started_at` dela (relógio do banco) é o início da passagem |
| P4 | Para cada termo e cada escopo, na ordem do catálogo: consome `collect(query)` e grava cada vaga bruta (§5) |
| P5 | Com `parar_por_conhecidas = true`, ao chegar a `parar_apos_conhecidas` vagas conhecidas seguidas, para de consumir aquela busca |
| P6 | Fecha a linha com `jobs_read`, `jobs_new`, `queries_failed`, `status` e `error`. Sai com 1 se o banco falhou ou se o status é `erro` ou `bloqueado`; senão, 0 |

Sem `--fonte`, a rodada faz a passagem de cada fonte de `buscas.yaml`, na ordem do arquivo, uma depois da outra, no mesmo processo (DOC-07 §2; AD-21 recusada). O código de saída da rodada é 1 se alguma passagem terminou com 1; senão, 0. Com `--fonte`, faz só a passagem daquela fonte (rodada à mão, plano B do LinkedIn).

A normalização e a deduplicação não rodam aqui: rodam num passo próprio da rodada, depois de todas as fontes (SP-03 §2; DOC-07 §2).

### 4.1 Cláusulas da passagem

- **CQ-SP01-04** Vaga conhecida é a que já estava em `raw_jobs` com `first_seen_at` anterior ao `started_at` da passagem em curso. Vaga gravada nesta mesma passagem por outra busca NÃO DEVE contar como conhecida.
- **CQ-SP01-05** Erro numa busca (exceção do coletor, `RequestFailed`) DEVE encerrar só aquela busca: soma 1 em `queries_failed`, anexa o erro em `error` e a passagem segue para a próxima busca.
- **CQ-SP01-06** A passagem DEVE fechar com `bloqueado` quando houve `SourceBlocked`; com `erro` quando todas as buscas falharam; com `ok` nos outros casos.
- **CQ-SP01-07** `SourceBlocked` DEVE encerrar a passagem (as buscas seguintes não rodam).
- **CQ-SP01-08** Falha do banco (conexão, escrita) DEVE encerrar a passagem com código 1; a linha fica `rodando` e a saúde a mostra como erro (DOC-03 §6). As vagas brutas já gravadas ficam com `normalized_at` nulo e entram na próxima normalização (SP-03 §2).
- **CQ-SP01-09** Fonte com `a_cada_dias = 1` roda em toda rodada. Fonte com `a_cada_dias = N` e N maior que 1 roda se a última passagem `ok` dela começou há pelo menos `(N − 1) × 24 + 12` horas, ou se não há passagem `ok`; senão, fica `pulada`.
- **CQ-SP01-10** Fonte ligada sem coletor no registro DEVE gravar linha `erro` com `error = "sem coletor"`.
- **CQ-SP01-11** A passagem DEVE ler `DATABASE_URL` do ambiente e, se ausente, do arquivo `.env` da raiz; ausente nos dois, sai com 1 e a mensagem `DATABASE_URL ausente: defina no ambiente ou no .env`.
- **CQ-SP01-15** Exceção não prevista numa passagem, fora das buscas, DEVE fechar a linha daquela fonte com `erro` (ou deixá-la `rodando`, se a exceção é do banco, CQ-SP01-08) e NÃO DEVE impedir a passagem das fontes seguintes da rodada.

### 4.2 Exemplos normativos da parada por conhecidas

`parar_apos_conhecidas = 3`, `parar_por_conhecidas = true`. «C» = conhecida, «N» = nova, «M» = gravada nesta passagem por outra busca.

| Sequência da busca | Lidas | Novas | Para em |
|---|---|---|---|
| N N C C C N N | 5 | 2 | 5ª vaga |
| C C N C C C | 6 | 1 | 6ª vaga |
| N N N (a fonte acabou) | 3 | 3 | fim da fonte |
| C C (a fonte acabou) | 2 | 0 | fim da fonte |
| M M M N N (a fonte acabou) | 5 | 2 | fim da fonte (M não conta como conhecida nem como nova) |
| C C C N com `parar_por_conhecidas = false` e 1 página de 4 vagas | 4 | 1 | fim da página (teto) |
| C M C C | 4 | 0 | 4ª vaga (M não zera a contagem de conhecidas seguidas) |

A vaga M é neutra: não soma nas conhecidas seguidas nem zera a contagem; só a N zera.

### 4.3 Exemplos normativos de `a_cada_dias`

Rodada às 06:17 de 30/11.

| `a_cada_dias` | Última passagem `ok` começou | Roda? |
|---|---|---|
| 1 | 29/11 15:00 (rodada manual) | sim |
| 2 | 29/11 06:17 | não, `pulada` (24 h < 36 h) |
| 2 | 28/11 06:17 | sim (48 h) |
| 2 | 28/11 15:00 (rodada manual) | sim (39 h 17 min) |
| 2 | 29/11 06:17 com `erro`, e 28/11 06:17 com `ok` | sim |
| 2 | nenhuma | sim |

## 5. Gravação da vaga bruta

| Situação | O que acontece | Conta como |
|---|---|---|
| `(source, source_job_id)` não existe | insere com `payload`, `search_area` e `search_scope` da busca; `first_seen_at` e `last_seen_at` = `now()` | nova |
| já existe, com `first_seen_at` anterior ao início da passagem | atualiza `payload` e `last_seen_at`; NÃO muda `search_area`, `search_scope` nem `first_seen_at` | conhecida |
| já existe, gravada nesta passagem | atualiza `payload` e `last_seen_at` | nem nova nem conhecida |

- **CQ-SP01-12** `search_area` e `search_scope` DEVEM ser gravados só na inserção e nunca alterados.
- **CQ-SP01-14** `jobs_new` DEVE contar só as inserções.

## 6. O cliente HTTP

| # | Regra |
|---|---|
| H1 | Antes de cada pedido, espera até completar `intervalo_s` desde o pedido anterior da mesma fonte |
| H2 | Timeout de `timeout_s` por pedido |
| H3 | Até 3 tentativas por pedido. Repetem: 429, 403, qualquer 5xx, timeout e erro de conexão |
| H4 | Espera entre tentativas: o `Retry-After` da resposta, se for número de segundos; senão 2 s e depois 4 s. Toda espera é limitada a `retry_after_max_s` |
| H5 | 429 ou 403 na 3ª tentativa: levanta `SourceBlocked` |
| H6 | 5xx, timeout ou erro de conexão na 3ª tentativa: levanta `RequestFailed` |
| H7 | Qualquer outro 4xx não se repete: levanta `RequestFailed` na hora. Redirecionamento (3xx) é seguido pelo cliente |

- **CQ-SP01-13** Nenhuma espera do cliente HTTP DEVE passar de `retry_after_max_s`.

### 6.1 Exemplos normativos do cliente

`intervalo_s = 0`, `retry_after_max_s = 60`.

| Respostas, em ordem | Esperas | Resultado |
|---|---|---|
| 200 | nenhuma | resposta |
| 429, 429, 200 | 2 s, 4 s | resposta |
| 429 `Retry-After: 10`, 200 | 10 s | resposta |
| 429 `Retry-After: 3600`, 200 | 60 s | resposta |
| 429, 429, 429 | 2 s, 4 s | `SourceBlocked` |
| 503, timeout, 501 | 2 s, 4 s | `RequestFailed` |
| 404 | nenhuma | `RequestFailed`, 1 pedido |
| 500, 200 | 2 s | resposta |

## 7. Invariantes (teste de propriedade)

- Com `parar_por_conhecidas = true` e `parar_apos_conhecidas = k`, a última vaga lida de uma busca é a k-ésima conhecida seguida, ou a última vaga que a fonte entregou dentro do teto; nunca uma vaga depois dela.
- Uma exceção no coletor de uma fonte nunca impede a passagem de outra fonte (CQ-SP01-15).

## 8. Sabotagem

| Sabotagem | O teste que DEVE ficar vermelho |
|---|---|
| Contar como conhecida toda vaga que já está no banco | o 5º exemplo de §4.2 |
| Contar como nova a vaga gravada nesta passagem por outra busca | CQ-SP01-14, o 5º exemplo de §4.2 |
| Tirar o teto de `retry_after_max_s` | o 4º exemplo de §6.1 |
| Pôr o `try` em volta do laço de buscas, e não de cada busca | CQ-SP01-05: 2 buscas, a 1ª levanta exceção, a 2ª traz 2 vagas novas; esperado `ok`, `jobs_new = 2`, `queries_failed = 1` |
| Usar `N × 24 − 2` em CQ-SP01-09 | o 1º exemplo de §4.3 |
| Tirar o isolamento entre passagens | CQ-SP01-15: 2 fontes, o `collect` da 1ª levanta exceção na criação, a 2ª traz 1 vaga; esperado linha `erro` da 1ª, linha `ok` da 2ª com `jobs_new = 1`, saída 1 |

## 9. Pendências

EA-05 (DOC-09).

## 10. Índice das cláusulas

CQ-SP01-01 a CQ-SP01-15.
