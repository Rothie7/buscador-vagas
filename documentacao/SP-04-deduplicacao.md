# SP-04 - Deduplicação e gravação da vaga
Projeto: buscador-vagas
Versão: 1.2 (aprovada)
Data: 2026-11-28
Papel: especificar em que vaga cada vaga bruta normalizada entra, quem cria e atualiza a linha de `jobs`, e o que a vaga mostra quando tem mais de uma fonte.
Consumidores: quem codifica `collector/dedup.py`; quem escreve os testes.
Histórico: v0.1 (2026-11-27, Renan): primeira versão. v0.2 (2026-11-28, Renan): esta spec passa a ser a única que grava `jobs`; a vaga é recalculada do conjunto das suas brutas; vagas já criadas nunca se juntam; regra para empresa e cidade nulas. v0.3 (2026-11-28, Renan): a vaga é montada por grupos de campos, cada grupo de uma bruta só (CQ-SP04-07); revisão técnica 3. v1.0 (2026-11-29, Renan): aprovada sem mudança de conteúdo. v1.1 (2026-11-29, na T2.5): 11º exemplo (duas fontes sem empresa) e a sabotagem da D3 apontada para ele: no 3º exemplo a sabotagem não pegava. v1.2 (2026-11-30): gravação em lote, a pedido do Renan («pode acelerar»): de cerca de 0,8 s para menos de 0,01 s por bruta.
Aprovação: Renan, 2026-11-29 («documentação aprovada»).
Deriva de: desenho inicial (`historico/desenho-inicial-2026-11-27.md`, §Normalização, Dedup); DOC-03; DOC-04 (AD-17, AD-19); revisão técnica 2, item 2.
Regido por: `CEREBRO\metodos\PADRAO-ouro.md`.

## 1. Escopo

**Faz:** recebe de SP-03 cada vaga bruta já normalizada ou descartada; liga a bruta a uma vaga (nova ou existente); recalcula a vaga a partir de todas as brutas ligadas a ela; apaga a vaga que ficou sem bruta.

**Não faz:** não normaliza campo (SP-03); não apaga vaga bruta (só a retenção de DOC-05 §4 apaga); não junta duas vagas que já existem.

## 2. As regras

| # | Regra |
|---|---|
| D1 | A vaga bruta que já tem `job_id` continua ligada à mesma vaga, mesmo que a normalização mude o cargo ou a cidade |
| D2 | `dedup_key = sha1(norm(cargo) | norm(company) | norm(city))`, com o cargo canônico, ou o título se o cargo for `Outro`; campo nulo entra como cadeia vazia |
| D3 | Vaga bruta sem `company` NÃO procura candidata: vira vaga própria (AD-19) |
| D4 | Vaga bruta sem `job_id` e com empresa: candidata é a vaga com o mesmo `dedup_key`, sem nenhuma bruta da mesma fonte, com `first_seen_at` nos últimos 30 dias |
| D5 | A candidata casa se `rapidfuzz.fuzz.token_set_ratio(norm(título), norm(título da candidata)) >= 90`; `token_set_ratio` cabe aqui porque a candidata já tem o mesmo cargo, empresa e cidade |
| D6 | Mais de uma candidata casa: vence a de maior pontuação; empate, a de menor `id` |
| D7 | Nenhuma casa: cria uma vaga nova e liga a bruta a ela |
| D8 | Descarte: a bruta fica com `job_id` nulo; se ela estava ligada a uma vaga, a ligação sai |
| D9 | Depois de ligar ou desligar, a vaga é recalculada de todas as brutas ligadas (§3); vaga sem nenhuma bruta é apagada |

## 3. Recalcular a vaga

Cada bruta ligada tem o seu resultado de SP-03. Os campos que dependem uns dos outros andam em **grupo**: o grupo inteiro vem de uma bruta só, e nunca um campo de uma fonte e o vizinho de outra. Misturar quebraria a vaga: o mínimo de salário de uma fonte com o máximo de outra pode dar mínimo maior que máximo, que o banco recusa (DOC-05 CQ-05-02); a cidade de uma com a região de outra mostraria um lugar que nenhuma das duas disse.

| Grupo | Campos | Vem de |
|---|---|---|
| link | `url` | a bruta de maior prioridade (§4) |
| data | `published_at`, `date_precision` | a bruta com a menor `published_at` |
| fontes | `sources` | todas as fontes das brutas, em ordem alfabética |
| identidade | `title`, `role_canonical`, `seniority`, `dedup_key` | a bruta de maior prioridade |
| empresa | `company` | a primeira bruta, na ordem de prioridade, com `company` não nulo |
| local | `work_mode`, `city`, `state`, `region`, `location_text` | a primeira bruta, na ordem de prioridade, com `region` diferente de `Não identificada`; nenhuma: a de maior prioridade |
| área | `area`, `area_rule` | a primeira bruta, na ordem de prioridade, com `area_rule` diferente de `reserva`; nenhuma: a de maior prioridade |
| contrato | `contract` | a primeira bruta, na ordem de prioridade, com `contract` diferente de `nao_informado` |
| salário | `salary_min`, `salary_max`, `salary_period`, `salary_text` | a primeira bruta, na ordem de prioridade, com `salary_min`, `salary_max` ou `salary_text` não nulo |
| trecho | `snippet` | a primeira bruta, na ordem de prioridade, com `snippet` não nulo |
| atualização | `updated_at` | `now()` |

Grupo sem nenhuma bruta que o preencha fica com os valores da bruta de maior prioridade (nulo ou reserva). Empate de prioridade: a bruta com o menor `first_seen_at`; empate, o menor `id`.

**Em lote (30/11/2026).** A gravação lê de uma vez o que um lote de até 500 brutas precisa (as vagas dos últimos 30 dias com as fontes de cada uma, e as brutas já ligadas às vagas tocadas), decide em memória na ordem das brutas e grava o lote numa transação. As regras D1 a D9 não mudam, e o resultado não depende do tamanho do lote (teste com lote de 1 e de 500). Duas gravações ao mesmo tempo NÃO DEVEM rodar: o `concurrency` do `coletar` (CQ-07-01) garante isso no GitHub; rodar o passo à mão com uma rodada em andamento cria vagas repetidas (aconteceu em 30/11: 205 vagas órfãs, apagadas).

## 4. Prioridade das fontes para o link

| Prioridade | Fontes |
|---|---|
| 1 | Gupy, Sólides |
| 2 | Catho, InfoJobs, LinkedIn, Indeed |
| 3 | Adzuna, Jooble |

## 5. Exemplos normativos

| Caso | Resultado |
|---|---|
| Gupy e Adzuna, mesmo cargo, empresa e cidade, títulos «Assistente Administrativo» e «Assistente Administrativo - Centro» | uma vaga; link da Gupy; `sources = {adzuna, gupy}` (`token_set_ratio` = 100) |
| Mesmo cargo e cidade, empresas «Lojas X» e «Lojas Y» | duas vagas (chaves diferentes) |
| Adzuna sem empresa e Gupy com empresa, mesmo título e cidade | duas vagas (D3) |
| Mesmo `dedup_key`, títulos «Vendedor Externo» e «Vendedor Interno» | duas vagas (`token_set_ratio` = 87,5) |
| Mesma fonte, vaga vista de novo | a mesma vaga (D1) |
| Reprocessamento muda o cargo canônico de uma bruta ligada | continua na mesma vaga; `dedup_key` recalculado; mesmo `id` |
| A única bruta de uma vaga passa a ser descartada no reprocessamento | a vaga é apagada |
| Vaga com Gupy (`published_at` 28/11) e Adzuna (26/11) | `published_at` 26/11, `url` da Gupy |
| Gupy com «a partir de R$ 1.800» (mínimo 1800, máximo nulo) e Adzuna com «até R$ 1.500» (máximo 1500) | salário inteiro da Gupy: mínimo 1800, máximo nulo; a gravação não é recusada |
| Gupy sem salário e Adzuna com R$ 2.000 a R$ 2.500 | salário inteiro da Adzuna |
| Adzuna e Jooble, as duas sem empresa, mesmo título e cidade (mesmo `dedup_key`) | duas vagas (D3) |

## 6. Cláusulas

- **CQ-SP04-01** Vaga bruta sem empresa NÃO DEVE ser ligada a vaga que tenha bruta de outra fonte.
- **CQ-SP04-02** `published_at` da vaga DEVE ser a menor entre as brutas ligadas.
- **CQ-SP04-03** `url` da vaga DEVE ser a da bruta de maior prioridade de §4.
- **CQ-SP04-04** A tabela de §5 DEVE estar copiada num teste.
- **CQ-SP04-05** Só esta spec DEVE escrever em `jobs`; a retenção (DOC-05 §4) só apaga.
- **CQ-SP04-06** Duas vagas que já existem NÃO DEVEM ser juntadas; vale mais uma vaga repetida que uma junção errada.
- **CQ-SP04-07** Os campos de um mesmo grupo de §3 DEVEM vir todos da mesma bruta.

## 7. Sabotagem

| Sabotagem | O que DEVE ficar vermelho |
|---|---|
| Limiar de 90 para 0 | o 4º exemplo de §5 |
| Ignorar D3 | o 11º exemplo de §5 (no 3º as chaves já diferem pela empresa, e a D3 nem é usada) |
| Recriar a vaga no reprocessamento | o 6º exemplo de §5 (`id` antes e depois) |
| Preencher o salário campo a campo | o 9º exemplo de §5 (o banco recusa mínimo 1800 com máximo 1500) |

## 8. Pendências

Nenhuma.

## 9. Índice das cláusulas

CQ-SP04-01 a CQ-SP04-07.
