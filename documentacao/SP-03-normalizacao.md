# SP-03 - Normalização
Projeto: buscador-vagas
Versão: 1.4 (aprovada)
Data: 2026-11-28
Papel: especificar como cada vaga bruta vira uma vaga normalizada ou um descarte, só com regras.
Consumidores: quem codifica `collector/normalize/`; quem escreve os testes; SP-04, que recebe o resultado.
Histórico: v0.1 (2026-11-27, Renan): primeira versão. v0.2 (2026-11-28, Renan): uma regra só de quando roda (`normalized_at`); `norm` definido; R2 tira só graus de senioridade e compara com `fuzz.ratio`; R3 só aceita «remoto» do texto em expressão explícita; R6 com contexto de salário e salário previsto ignorado; R7 com escopo da busca; R8 relativa contada de `last_seen_at`; dicionário de teste. v0.3 (2026-11-28, Renan): R3 passo 4, a busca remota pelo filtro da fonte conta como remota (AD-25); revisão técnica 3. v1.0 (2026-11-29, Renan): aprovada sem mudança de conteúdo. v1.1 (2026-11-29, na T2.4): §9, as leituras de implementação da T2.4. v1.2 (2026-11-29): descarte `banco_de_talentos` em §5 (EF-11). v1.3 (2026-12-01, Renan): R3 passo 4 só para fonte com filtro conferido; LinkedIn fora (AD-31). v1.4 (2026-12-01, Renan): R3: «modalidade remota» no texto conta como remoto, para a descrição completa das páginas (AD-32).
Aprovação: Renan, 2026-11-29 («documentação aprovada»).
Deriva de: desenho inicial (`historico/desenho-inicial-2026-11-27.md`, §Normalização); DOC-03; DOC-04 (AD-01, AD-15, AD-17); revisão técnica 2, itens 1, 5 e 9.
Regido por: `CEREBRO\metodos\PADRAO-ouro.md`; `CEREBRO\metodos\METODO-testes.md`.

## 1. Escopo

**Faz:** para cada vaga bruta pendente, chama o `extract` da fonte (SP-02 §4), aplica R1 a R8 e devolve uma vaga normalizada ou um descarte para SP-04, que grava.

**Não faz:** não chama modelo de IA (CQ-01-01); não estima campo ausente (CQ-01-02); não decide em que vaga a bruta entra (SP-04); não grava em `jobs`.

## 2. Quando roda

| Situação | Vagas brutas normalizadas |
|---|---|
| Passo `normalizar` da rodada, depois de todas as passagens (DOC-07 §2), mesmo que alguma tenha falhado | toda vaga bruta com `normalized_at` nulo ou anterior a `last_seen_at` |
| Comando `python -m collector.reprocess` | todas |

Ao terminar uma vaga bruta, grava `normalized_at = now()`.

- **CQ-SP03-01** A normalização e a gravação de SP-04 DEVEM atualizar a vaga existente no lugar; o `id` e o `first_seen_at` de `jobs` NÃO DEVEM mudar num reprocessamento.
- **CQ-SP03-02** Toda regra de R1 a R8 DEVE ter teste que copia a tabela de exemplos da regra.
- **CQ-SP03-03** Os dicionários e as listas de palavras DEVEM morar em `config/`, e não no código.
- **CQ-SP03-04** `area_rule` DEVE ser gravado em toda vaga.
- **CQ-SP03-05** Campo sem regra que decida DEVE receber o valor de reserva da regra, nunca um valor estimado.
- **CQ-SP03-06** A normalização da mesma vaga bruta com os mesmos arquivos de `config/` DEVE dar sempre o mesmo resultado.

## 3. Texto normalizado

`norm(s)`, nesta ordem:

| # | Passo |
|---|---|
| 1 | minúsculas |
| 2 | sem acento (`unicodedata` NFKD, sem as marcas) |
| 3 | todo caractere que não é letra, dígito, `/`, `+` ou `#` vira espaço |
| 4 | espaços colapsados e as pontas aparadas |

`limpar_titulo(t)`, aplicado ao título original antes de `norm` em R2: tira `(a)`, `(o)`, `/a` e `/o` colados a uma palavra; tira texto entre parênteses que contém dígito; tira, depois de `-` ou `|`, as expressões «vaga afirmativa», «pcd», «exclusiva para pcd», «banco de talentos».

| Entrada | `norm(limpar_titulo(...))` |
|---|---|
| Auxiliar Administrativo(a) - PCD | auxiliar administrativo |
| Analista de Marketing (Cód. 1234) | analista de marketing |
| Desenvolvedor C#/.NET | desenvolvedor c#/ net |

Nas tabelas de regex deste documento, `\|` é o `|` da regex, escapado só por causa da tabela.

## 4. As regras

### R1. Área

**Entrada:** cargo canônico (R2), `title`, `source_category`, `search_area`.
**Lógica, na ordem; a primeira que decide vence:**

| # | Regra | `area_rule` |
|---|---|---|
| 1 | O cargo canônico tem área em `cargos.yaml` | `dicionario` |
| 2 | Uma palavra-chave de `areas.yaml` aparece em `norm(title)` como palavra inteira | `palavra_chave` |
| 3 | `source_category` está em `categorias_fonte` de uma área | `fonte` |
| 4 | `search_area` da vaga bruta | `busca` |
| 5 | Nenhuma | `reserva`, área `Outras` |

**Desempate na regra 2:** a palavra-chave mais longa em caracteres; empate, a área que vem primeiro em `areas.yaml`.

Exemplos com o dicionário de teste de `collector/tests/dados/` (CQ-SP03-09):

| Título | Cargo no dicionário | Categoria | Busca | Área | `area_rule` |
|---|---|---|---|---|---|
| Assistente Administrativo | assistente administrativo, Administrativo | | Atendimento | Administrativo | `dicionario` |
| Analista de Social Media Jr | (não está) | | Atendimento | Marketing e comunicação | `palavra_chave` («social media») |
| Operador de Empilhadeira | (não está) | Logistics & Warehouse Jobs | Transporte | Logística | `fonte` |
| Colaborador Loja 12 | (não está) | | Varejo | Varejo | `busca` |

### R2. Cargo canônico

**Entrada:** `title`.
**Lógica:** `t = norm(limpar_titulo(title))`; tira de `t` só os graus de senioridade (as regex de `junior`, `pleno`, `senior` e `estagio` de R5); os de `lideranca` e `especialista` ficam, porque fazem parte do cargo. Procura `t` nos sinônimos de `cargos.yaml`; achou, devolve o canônico. Senão, `rapidfuzz.fuzz.ratio(t, sinônimo)` contra todos os sinônimos e aceita o maior `>= 90`.
**Desempate:** maior pontuação; empate, o primeiro canônico em `cargos.yaml`.
**Saída de reserva:** `Outro`.

| Título | Cargo canônico (dicionário de teste) |
|---|---|
| Assistente Administrativo Jr | assistente administrativo |
| Auxiliar Administrativo(a) - PCD | auxiliar administrativo |
| Assist. Administrativo | assistente administrativo (`ratio("assist administrativo", "assistente administrativo")` = 91,3) |
| Gerente de Vendas | gerente de vendas |
| Ajudante de Motorista | Outro (`ratio` com «motorista» = 60) |
| Mágico de Festas | Outro |

### R3. Modalidade

**Entrada:** `work_mode_hint`, `title`, `text_for_rules`, `search_scope` da vaga bruta, `REMOTO_POR_FILTRO` da fonte (SP-02 CQ-SP02-07).
**Lógica:** 1) `work_mode_hint` pelo mapa da fonte em `palavras.yaml`; 2) senão, as regex do título; 3) senão, as regex do texto; 4) senão, se `search_scope = remoto_br` e a fonte tem `REMOTO_POR_FILTRO = True`, `remoto` (AD-25: a busca pediu só remotas pelo filtro da fonte). Só vale para fonte cujo filtro foi conferido; o LinkedIn declara `False` (AD-31). O passo 4 só decide quando os três primeiros deram `nao_informada`; o empate de `remoto` com `presencial` num texto continua `nao_informada` e não passa ao passo 4.

| Valor | No título (sobre `norm`) | No texto (sobre `norm`) |
|---|---|---|
| `hibrido` | `\bhibrid[oa]\b`, `\bsemi ?presencial\b` | as mesmas |
| `remoto` | `\bremot[oa]\b`, `\bhome ?office\b`, `\bteletrabalho\b` | só `\b(trabalho\|vaga\|modelo\|regime\|modalidade) remot[oa]\b`, `\b100 remot[oa]\b`, `\bhome ?office\b`, `\bteletrabalho\b` |
| `presencial` | `\bpresencial\b` | a mesma |

**Desempate num mesmo texto:** `hibrido` casou, vence `hibrido`; casaram `remoto` e `presencial`, vence `nao_informada`. **Reserva:** `nao_informada`.

| Título | Texto | Escopo e fonte | Modalidade |
|---|---|---|---|
| Analista de Marketing (Remoto) | | `rj` | `remoto` |
| Vendedor | Modelo híbrido, 3x presencial | `rj` | `hibrido` |
| Atendente | Vaga presencial ou home office | `rj` | `nao_informada` |
| Técnico de Suporte | Atendimento com acesso remoto aos clientes | `rj` | `nao_informada` |
| Recepcionista | Horário comercial | `rj` | `nao_informada` |
| Analista de Conteúdo | Produção de textos para blog | `remoto_br`, fonte com filtro | `remoto` (passo 4) |
| Analista de Conteúdo | Produção de textos para blog | `remoto_br`, fonte sem filtro | `nao_informada` |
| Designer | Modelo híbrido no Centro | `remoto_br`, fonte com filtro | `hibrido` (passo 3 decide antes) |
| Analista de Suporte | Modalidade: Remoto. Horário comercial | `rj` | `remoto` (passo 3; «modalidade remota», AD-32) |

### R4. Contrato [EM ABERTO: EA-06]

**Entrada:** `contract_hint`, `title`, `text_for_rules`.
**Lógica:** 1) `contract_hint` pelo mapa da fonte em `palavras.yaml`; 2) senão, as regex do título; 3) senão, do texto.

| Valor | Regex sobre `norm` |
|---|---|
| `estagio` | `\bestagi(o\|ario\|aria)\b` |
| `aprendiz` | `\b(jovem\|menor) aprendiz\b`, `\baprendiz\b` |
| `temporario` | `\btemporari[oa]\b` |
| `pj` | `\bpj\b`, `\bpessoa juridica\b` |
| `clt` | `\bclt\b`, `\bcarteira assinada\b`, `\befetiv[oa]\b` |
| `autonomo` | `\bautonom[oa]\b`, `\bfreelancer?\b`, `\bfreela\b` |
| `cooperado` | `\bcooperad[oa]\b` |

**Desempate:** o casamento que começa mais cedo no texto. **Reserva:** `nao_informado`.

| Título | Texto | Contrato |
|---|---|---|
| Estágio em RH | | `estagio` |
| Desenvolvedor | Contratação CLT ou PJ | `clt` |
| Designer | PJ ou CLT, a combinar | `pj` |
| Motorista | | `nao_informado` |

### R5. Senioridade

**Entrada:** só `title`.

| Valor | Regex sobre `norm(title)` |
|---|---|
| `estagio` | `\bestagi(o\|ario\|aria)\b` |
| `junior` | `\bjunior\b`, `\bjr\b`, `\bi\b` |
| `pleno` | `\bpleno\b`, `\bpl\b`, `\bii\b` |
| `senior` | `\bsenior\b`, `\bsr\b`, `\biii\b` |
| `especialista` | `\bespecialista\b` |
| `lideranca` | `\b(coordenador\|gerente\|supervisor\|lider\|head)a?\b` |

**Desempate:** o casamento que começa mais cedo no título. **Reserva:** `nao_informada`.

| Título | Senioridade |
|---|---|
| Analista Financeiro Pl | `pleno` |
| Assistente Administrativo II | `pleno` |
| Coordenadora de Vendas | `lideranca` |
| Auxiliar de Limpeza | `nao_informada` |

### R6. Salário

**Entrada:** `salary_min_num`, `salary_max_num`, `salary_period_hint`, `salary_is_predicted`, `title`, `text_for_rules`.
**Lógica:**

| # | Passo |
|---|---|
| 1 | `salary_is_predicted` verdadeiro: ignora os campos numéricos e segue para o passo 3 |
| 2 | Há `salary_min_num` ou `salary_max_num`: usa os números; período pelo `salary_period_hint` (mapa da fonte), senão `mes` |
| 3 | No título e no texto, procura «a combinar»: achou e não há número, `salary_text = A combinar` |
| 4 | Procura valores só em contexto de salário: no título, ou nos 40 caracteres depois de «salário», «remuneração», «faixa salarial» ou «bolsa» |
| 5 | Lê o primeiro casamento, nesta ordem de padrões: `de R$ X a R$ Y` e `R$ X a R$ Y` (mínimo X, máximo Y); `até R$ X` (máximo X); `a partir de R$ X` (mínimo X); `R$ X` (mínimo e máximo X) |
| 6 | Achou dois ou mais valores diferentes que não formam faixa: nada (campos nulos) |

Número em formato brasileiro: `5.000`, `5.000,00`, `5000`, `5000,00`. **Período:** `/hora`, `por hora`, `hora` logo depois do valor: `hora`; `/dia`, `por dia`, `diária`: `dia`; `/ano`, `por ano`, `anual`: `ano`; senão `mes`. **Bordas:** valor menor que 1 ou maior que 1.000.000 é ignorado.

| Entrada | `salary_min` | `salary_max` | período | `salary_text` |
|---|---|---|---|---|
| Salário: R$ 5.000 | 5000.00 | 5000.00 | `mes` | nulo |
| Faixa salarial de R$ 3.001 a R$ 4.000 | 3001.00 | 4000.00 | `mes` | nulo |
| Salário até R$ 2.000,00 | nulo | 2000.00 | `mes` | nulo |
| Remuneração a partir de R$ 1.800 | 1800.00 | nulo | `mes` | nulo |
| Salário R$ 25/hora | 25.00 | 25.00 | `hora` | nulo |
| Salário a combinar | nulo | nulo | nulo | A combinar |
| Vale-refeição de R$ 30 por dia | nulo | nulo | nulo | nulo (fora de contexto) |
| Salário R$ 2.000 + bônus de R$ 500 | nulo | nulo | nulo | nulo (dois valores, passo 6) |
| Adzuna com `salary_min = 48000` e salário previsto | nulo | nulo | nulo | nulo |

### R7. Localidade e região

**Entrada:** `city`, `state_uf`, `state_name` (convertido pelo `estados.yaml`), `location_text`, modalidade (R3), `search_scope`.
**Lógica, na ordem:**

| # | Situação | Resultado |
|---|---|---|
| 1 | Modalidade `remoto` | `region = Remoto`; guarda cidade e UF se houver |
| 2 | UF reconhecida e diferente de RJ | descarte `fora_do_rj` |
| 3 | `norm(city)` é município de `regioes-rj.yaml` e a UF é RJ ou ausente | cidade com a grafia do IBGE, `state = RJ`, `region` do arquivo |
| 4 | `norm(city)` é município de outra UF em `municipios-br.yaml` e a UF é ausente | descarte `fora_do_rj` |
| 5 | Nenhuma das anteriores e `search_scope = remoto_br` | descarte `fora_do_rj` (vaga não remota de busca nacional, sem prova de que é do RJ) |
| 6 | Nenhuma das anteriores e `search_scope = rj` | `region = Não identificada` [EM ABERTO: EA-10]; `location_text` guarda o texto da fonte |

**Desempate:** cidade com o mesmo nome no RJ e em outra UF, com UF ausente: vence o RJ.

| Modalidade | Cidade | UF | Escopo | Resultado |
|---|---|---|---|---|
| `presencial` | Duque de Caxias | RJ | `rj` | a região de Duque de Caxias no arquivo |
| `hibrido` | São Paulo | SP | `rj` | descarte `fora_do_rj` |
| `remoto` | São Paulo | SP | `remoto_br` | Remoto |
| `nao_informada` | Niterói | | `rj` | a região de Niterói no arquivo |
| `presencial` | | RJ | `rj` | Não identificada |
| `presencial` | | | `remoto_br` | descarte `fora_do_rj` |

- **CQ-SP03-07** Vaga com modalidade diferente de `remoto` e fora do estado do Rio DEVE ser descartada com `fora_do_rj` e NÃO DEVE entrar em `jobs`.

### R8. Data de publicação

**Entrada:** `published_at`, `relative_date_text`, `date_precision` do `extract`; `first_seen_at` e `last_seen_at` da vaga bruta. A data relativa é contada de `last_seen_at`, que muda junto com o payload; assim «há 2 dias» visto no dia 0 e «há 5 dias» visto no dia 3 dão a mesma data.

| A fonte deu | `published_at` | `date_precision` |
|---|---|---|
| data e hora | a data da fonte | `exata` |
| só a data da última atualização | essa data | `atualizacao` |
| «hoje» ou «há N horas» | `last_seen_at` menos N horas («hoje»: N = 0) | `relativa` |
| «ontem» | `last_seen_at` menos 1 dia | `relativa` |
| «há N dias» | `last_seen_at` menos N dias | `relativa` |
| «há mais de 30 dias» | `last_seen_at` menos 30 dias | `relativa` |
| nada | `first_seen_at` | `primeira_vez_vista` |

**Borda:** data mais de 1 hora à frente de `last_seen_at`: usa `first_seen_at` com `primeira_vez_vista`.

| `last_seen_at` | Texto | `published_at` |
|---|---|---|
| 30/11 06:20 | há 2 dias | 28/11 06:20 |
| 03/12 06:20 | há 5 dias | 28/11 06:20 |
| 30/11 06:20 | ontem | 29/11 06:20 |

## 5. Descartes

| Situação | `discard_reason` |
|---|---|
| `url` ausente ou vazio | `sem_link` |
| `title` ausente ou vazio | `sem_titulo` |
| R7 regras 2, 4 e 5 | `fora_do_rj` |
| A fonte marca a vaga como banco de talentos (`banco_de_talentos` em `palavras.yaml`, como o `vacancy_type_talent_pool` da Gupy), ou `norm(title)` contém «banco de talentos» (EF-11) | `banco_de_talentos` |

- **CQ-SP03-08** Vaga bruta descartada DEVE ficar em `raw_jobs` com `discard_reason` preenchido e `job_id` nulo.
- **CQ-SP03-09** Os testes de R1 a R8 DEVEM usar os arquivos fixos de `collector/tests/dados/`, e não os de `config/`.

## 6. Sabotagem

| Sabotagem | O que DEVE ficar vermelho |
|---|---|
| Pôr a regra 4 de R1 (busca) antes da 2 (palavra-chave) | o 2º exemplo de R1 (a área vira Atendimento) |
| Tirar o desempate de R3 | o 3º exemplo de R3 |
| Aceitar `remoto` solto no texto | o 4º exemplo de R3 |
| Aplicar o passo 4 de R3 sem olhar `REMOTO_POR_FILTRO` | o 7º exemplo de R3 |
| Aceitar presencial fora do RJ | o 2º exemplo de R7 |
| Contar a data relativa de `first_seen_at` | o 2º exemplo de R8 |
| Usar `token_set_ratio` em R2 | o 5º exemplo de R2 |

## 7. Leituras de implementação (T2.4, 29/11/2026)

Pontos que o texto acima deixava em aberto e que o código decidiu assim; mudar qualquer um é mudar esta spec.

- **R3:** o empate de `remoto` com `presencial` decide `nao_informada` já no título; o texto não é lido depois.
- **R6:** «a combinar» só vale quando os passos 4 a 6 não acharam nenhum valor; com valor achado, vale o valor. Faixa com mínimo maior que o máximo fica sem salário. Sem mapa de período por fonte ainda (revisão 3, N9), número dado pela fonte vale por mês.
- **R7 regra 6:** a cidade não reconhecida não é gravada em `city`; o texto da fonte fica em `location_text`.
- **Ordem dos descartes:** `sem_link`, `sem_titulo`, `banco_de_talentos`, e só então R7.
- **Regiões:** até a EA-04 fechar, `config/regioes-rj.yaml` tem os 92 municípios do IBGE numa região só, «Não identificada» (DOC-08 §6); a cidade já sai com a grafia do IBGE.
- **Dicionários de produção:** `areas.yaml` e `cargos.yaml` são uma proposta inicial, a revisar com a usuária (EA-05); `estados.yaml` e `municipios-br.yaml` saem da API do IBGE.

## 8. Pendências

EA-04, EA-06, EA-10 (DOC-09).

## 9. Índice das cláusulas

CQ-SP03-01 a CQ-SP03-09.
