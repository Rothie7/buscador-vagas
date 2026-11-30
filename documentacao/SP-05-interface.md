# SP-05 - Interface do site
Projeto: buscador-vagas
Versão: 1.7 (aprovada)
Data: 2026-11-28
Papel: o que cada tela tem e diz, sem regra de negócio na tela.
Consumidores: quem constrói `web/`; o Renan, que confere a tela contra esta lista.
Histórico: v0.1 (2026-11-27, Renan): primeira versão. v0.2 (2026-11-28, Renan): `Remoto` sai do filtro de região (a região filtra só as não remotas); trecho no card; parâmetros da URL; precedência das cores; o que a saúde lê. v0.3 (2026-11-28, Renan): bloco Classificação e faixa de classificação parada (CQ-SP05-13); tamanho do banco pela função `db_size_bytes()`; revisão técnica 3. v1.0 (2026-11-29, Renan): aprovada sem mudança de conteúdo. v1.1 (2026-11-29, na onda 3): a saúde lê a classificação pela função `saude_classificacao()` (DOC-05 §2.3). v1.2 (2026-11-30, Renan): §5.1 botão Copiar (AD-27, CQ-SP05-14) e §5.2 visual aprovado. v1.3 (2026-11-30, Renan): «Nova» pela data de publicação, até 48 horas, e os dias de postada em destaque no card (CQ-SP05-15). v1.4 (2026-11-30): o link do e-mail passa a trazer a sessão (fluxo implícito) e funciona em qualquer aparelho, porque falhava em outro aparelho ou navegador (relato da usuária). v1.5 (2026-11-30, Renan): §3: login com e-mail e senha (AD-29); o link mágico sai. v1.6 (2026-11-30, Renan): cor principal laranja (#C2410C) no lugar do violeta. v1.7 (2026-11-30, Renan): a lista diz quando foi a última busca (§4.1.1, CQ-SP05-16).
Aprovação: Renan, 2026-11-29 («documentação aprovada»).
Deriva de: DOC-01 §6; DOC-03; DOC-04 (AD-10, AD-11, AD-14, AD-15); revisão técnica 2, item 7 e decisões do Renan de 28/11.
Regido por: `CEREBRO\metodos\PADRAO-ouro.md`.

## 1. Escopo

**Faz:** três telas: entrar, lista de vagas e saúde. Lê no servidor `jobs`, `collector_runs`, contagens de `raw_jobs` e o tamanho do banco.

**Não faz:** não tem página de vaga (AD-10); não escreve no banco (CQ-04-01); não tem busca por texto nem ordenação por salário (AD-11).

## 2. Telas por perfil

| Tela | Rota | Usuária | Renan | Sem sessão |
|---|---|---|---|---|
| Entrar | `/entrar` | vê | vê | vê |
| Lista de vagas | `/` | vê | vê | vai para `/entrar` |
| Saúde | `/saude` | recebe 404 | vê | vai para `/entrar` |

## 3. Entrar

Login com e-mail e senha (AD-29).

| Elemento | Texto literal |
|---|---|
| Título | Buscador de Vagas |
| Campos | E-mail; Senha |
| Botão | Entrar |
| E-mail ou senha errados | E-mail ou senha incorretos. |

- **CQ-SP05-01** A tela de entrar NÃO DEVE dizer se o e-mail existe ou está na lista de acesso: o erro é o mesmo para e-mail desconhecido e senha errada.
- **CQ-SP05-02** E-mail fora da lista de acesso que chegue a ter sessão DEVE receber «Este e-mail não tem acesso.» e nenhum dado.

## 4. Lista de vagas

### 4.1 Filtros

Ficam na URL; seleção múltipla repete o parâmetro (`?regiao=Capital&regiao=Baixada%20Fluminense`). Valor que não está na lista de opções é ignorado.

| Filtro | Parâmetro | Opções | Seleção | Vazio |
|---|---|---|---|---|
| Região | `regiao` | as regiões de `regioes-rj.yaml` e `Não identificada` [EM ABERTO: EA-04] | várias | todas |
| Área | `area` | as 19 áreas, cada uma com a contagem de vagas para os outros filtros | várias | todas |
| Modalidade | `modalidade` | Remoto, Presencial, Híbrido, Não informada | várias | todas |
| Período | `periodo` | `24h`, `7d`, `30d` (Últimas 24 horas, Últimos 7 dias, Últimos 30 dias) | uma | `7d` |
| Contrato | `contrato` | os valores de DOC-03 §3.3, com o texto do card; `nao_informado` como Não informado | várias | todos |

- **CQ-SP05-03** O filtro de região DEVE valer só para vagas não remotas: com regiões marcadas, a lista mostra as vagas não remotas dessas regiões e todas as remotas que passam nos outros filtros. Para não ver remotas, desmarca-se Remoto na modalidade.
- **CQ-SP05-04** O período DEVE ser contado sobre `published_at`.
- **CQ-SP05-05** A contagem de cada área DEVE considerar todos os filtros, menos o de área.

| Filtros | Mostra |
|---|---|
| região Baixada Fluminense | presenciais, híbridas e não informadas da Baixada, e todas as remotas |
| região Baixada Fluminense, modalidade Presencial | só presenciais da Baixada |
| modalidade Remoto | só remotas, de qualquer região |

### 4.1.1 Última busca

Abaixo do total de vagas, a lista diz quando terminou a última busca: «Última busca: hoje às 06:31», «Última busca: ontem às 06:28» ou «Última busca: 28/11 às 06:30» (hora de Brasília), pelo maior `finished_at` de `collector_runs` com status `ok`. Sem nenhuma: «Ainda não houve busca».

- **CQ-SP05-16** A lista DEVE mostrar a hora da última busca concluída, na hora de Brasília (Renan, 30/11: «gostaria que aparecesse na tela a informação dizendo quando a última busca foi feita»).

### 4.2 Ordem e paginação

- **CQ-SP05-06** A ordem DEVE ser `published_at` decrescente; empate, `first_seen_at` decrescente; empate, `id` decrescente.
- **CQ-SP05-07** A lista DEVE mostrar 50 cards por página, com «Anterior» e «Próxima» (`?pagina=2`).

### 4.3 Sem resultado

| Situação | Texto literal |
|---|---|
| Filtros sem vaga | Nenhuma vaga com esses filtros. Tente outro período ou mais regiões. |
| Banco vazio | Ainda não há vagas. A primeira busca roda no próximo horário agendado. |

## 5. Card

Mostra todo campo que a vaga tiver; campo ausente não aparece.

| Linha | Conteúdo | Exemplo |
|---|---|---|
| 1 | `title`; ao lado, o selo de data: «Nova · postada hoje» ou «Nova · há 1 dia» (amarelo) quando `published_at` tem até 48 horas e a precisão não é `primeira_vez_vista`; senão «Postada há N dias» (cinza), com o verbo da precisão (DOC-03 §3.2) | Assistente Administrativo · Nova · postada hoje |
| 2 | `company` | Empresa Exemplo |
| 3 | `city`/`state` · `region`, ou `location_text`; remota: «Remoto» e a cidade, se houver | Duque de Caxias/RJ · (região) |
| 4 | `work_mode` · `contract` · `seniority` | Presencial · CLT · Júnior |
| 5 | salário: «R$ 2.500 a R$ 3.000 por mês», «Até R$ 2.000 por mês», «A partir de R$ 1.800 por mês», «R$ 25 por hora», com o período de DOC-03 §3.6; ou `salary_text` | R$ 2.500 a R$ 3.000 por mês |
| 6 | `snippet` | Atendimento a clientes, organização de documentos... |
| 7 | `area` | Administrativo |
| 8 | fontes pelo nome de exibição (§7); a data foi para o selo da linha 1 | Gupy, Adzuna |
| 9 | botão Ver vaga | Ver vaga |

- **CQ-SP05-08** Ver vaga DEVE abrir `url` em nova aba com `rel="noopener noreferrer"`.
- **CQ-SP05-09** Campo nulo NÃO DEVE gerar rótulo vazio nem «Não informado» no card, salvo a modalidade.

### 5.1 Botão Copiar (AD-27)

Ao lado de Ver vaga, o botão **Copiar** põe na área de transferência o texto da vaga, para a usuária colar na IA que escreve a divulgação. O texto, uma linha por campo que a vaga tiver, na ordem: título; empresa; local; modalidade, contrato e senioridade; salário; trecho; `Link: ` e a `url`. Depois de copiar, o botão diz «Copiado» por 2 segundos.

- **CQ-SP05-15** «Nova» DEVE valer só para vaga publicada há no máximo 48 horas (`published_at`), e não para a vista pela primeira vez há pouco (Renan, 30/11: «uma vaga nova é uma vaga que foi publicada dentro de 48h no máximo»).
- **CQ-SP05-14** O texto copiado DEVE seguir a ordem acima e NÃO DEVE ter linha vazia por campo ausente.

### 5.2 Visual aprovado (30/11/2026)

O Renan aprovou a proposta visual: cor principal violeta (`#7C3AED`), trocada por laranja (`#C2410C`) pelo Renan no mesmo dia, a logo do Lavra no topo, títulos em Nunito e texto em Inter, cards de cantos arredondados com uma bolinha colorida por área, selo «Nova» amarelo, salário em verde, trecho em até 3 linhas. Os filtros ficam numa coluna à esquerda no computador e numa gaveta aberta pelo botão «Filtros (n)» no celular, em grupos (Modalidade, Contrato, Região do RJ, Área); cada opção é um botão de ligar e desligar, e os filtros ligados aparecem em cima da lista com um × para tirar. O período fica em três botões (24 horas, 7 dias, 30 dias) no topo.

## 6. Saúde (só o Renan)

| Bloco | Conteúdo | Lê |
|---|---|---|
| Última rodada | data, hora e duração (do primeiro `started_at` ao último `finished_at` do mesmo `batch_id`) | `collector_runs` |
| Por fonte | última passagem: status, lidas, novas, buscas com erro, erro; as 7 últimas em linha | `collector_runs` |
| Classificação | vagas brutas esperando classificação (`normalized_at` nulo ou anterior a `last_seen_at`); data e hora da última classificação (o maior `normalized_at`) | a função `saude_classificacao()` (DOC-05 §2.3), pelo `rpc` |
| Banco | tamanho em MB e a fração dos 500 MB | a função `db_size_bytes()` (DOC-05 §2), pelo `rpc` |
| Vagas | total; novas nas últimas 24 horas; descartes nas últimas 24 horas por motivo | `jobs`; `raw_jobs` com `discard_reason` e `normalized_at` |

Cor da fonte, pela primeira linha que vale:

| # | Cor | Quando |
|---|---|---|
| 1 | vermelho | a última passagem que não é `pulada` está em `erro` ou `bloqueado`, ou alguma está `rodando` há mais de 2 horas |
| 2 | amarelo | as 3 últimas passagens `ok` têm `jobs_new = 0`, ou a última `ok` tem `queries_failed > 0` |
| 3 | cinza | a última passagem é `pulada`; mostra o dia em que a fonte roda de novo |
| 4 | verde | o resto |

- **CQ-SP05-10** `/saude` DEVE responder 404 para qualquer sessão que não seja a do e-mail do mantenedor.
- **CQ-SP05-11** A página DEVE mostrar a faixa vermelha «Nenhuma rodada nas últimas 36 horas. Confira se o agendamento do GitHub Actions foi desligado.» quando não houver passagem nas últimas 36 horas.
- **CQ-SP05-12** Passagem `rodando` há mais de 2 horas DEVE aparecer em vermelho.
- **CQ-SP05-13** A página DEVE mostrar a faixa vermelha «A classificação das vagas está parada: há vagas coletadas há mais de 36 horas que não chegaram à lista.» quando houver vaga bruta esperando classificação com `last_seen_at` de mais de 36 horas. Sem isso, uma falha do passo `normalizar` deixaria as fontes verdes e a lista parada.

| Vagas brutas esperando | A mais antiga vista há | Faixa |
|---|---|---|
| 0 | | não |
| 120 | 3 horas (a rodada de hoje ainda classificando) | não |
| 340 | 40 horas | sim |

## 7. Nome de exibição das fontes

| `source` | Exibição |
|---|---|
| `gupy` | Gupy |
| `adzuna` | Adzuna |
| `jooble` | Jooble |
| `indeed` | Indeed |
| `catho` | Catho |
| `infojobs` | InfoJobs |
| `solides` | Sólides |
| `linkedin` | LinkedIn |

## 8. Pendências

EA-04, EA-16 (DOC-09).

## 9. Índice das cláusulas

CQ-SP05-01 a CQ-SP05-16.
