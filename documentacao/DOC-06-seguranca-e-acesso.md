# DOC-06 - Segurança e acesso
Projeto: buscador-vagas
Versão: 1.2 (aprovada)
Data: 2026-11-28
Papel: quem entra, como entra, onde ficam os segredos e que dado pessoal o sistema guarda.
Consumidores: quem codifica o login e o `middleware.ts`; quem configura o GitHub, a Vercel e o Supabase.
Histórico: v0.1 (2026-11-27, Renan): primeira versão; acesso de AD-14; limite do e-mail padrão do Supabase conferido em 27/11. v0.2 (2026-11-28, Renan): exemplos gravados anonimizados; a busca de segredos procura e-mail e telefone com padrão preciso; o que o site lê. v0.3 (2026-11-28, Renan): telefone só com separador e teste dos padrões (CQ-06-05); tamanho do banco por função; revisão técnica 3. v1.0 (2026-11-29, Renan): aprovada sem mudança de conteúdo. v1.1 (2026-11-29, na T1.3): os exemplos que casam em CQ-06-05 passam a ser descritos, e não escritos, porque a busca de CQ-06-01 os achava no próprio documento; a sabotagem usa um número de 10 dígitos; o JWT exige as três partes, porque o link das vagas da Gupy leva um base64 de JSON que também começa com `eyJ` (T2.1). v1.2 (2026-11-30, Renan): §3: a usuária na equipe do Supabase (AD-28), sem SMTP próprio.
Aprovação: Renan, 2026-11-29 («documentação aprovada»).
Deriva de: DOC-04 (AD-04, AD-13, AD-14); documentação do Supabase Auth.
Regido por: `CEREBRO\metodos\PADRAO-ouro.md`.

## 1. Inventário dos dados

| Dado | Onde | Classificação | Tratamento |
|---|---|---|---|
| E-mail da usuária e do Renan | variáveis da Vercel; `auth.users` do Supabase | pessoal | NUNCA no repositório, que é público |
| Anúncio de vaga (título, empresa, cidade, salário, trecho) | `jobs`, `raw_jobs` | público, publicado pela empresa | sem tratamento especial |
| Nome ou contato de recrutador dentro do `payload` | `raw_jobs.payload` | pessoal de terceiro, publicado pela fonte | o site não mostra; nos exemplos gravados do repositório, anonimizado (SP-02 CQ-SP02-05) |
| `DATABASE_URL`, chave de serviço do Supabase, chaves das fontes | segredos do GitHub Actions e da Vercel; `.env` local | segredo | NUNCA no repositório; `.env` está no `.gitignore` |

## 2. Repositório público

- **CQ-06-01** Nenhum arquivo versionado DEVE conter e-mail pessoal, telefone, senha, chave ou `DATABASE_URL`. O `testes.yml` procura, em todo o repositório, `postgres(ql)?://`, JWT (`eyJ` seguido de três partes separadas por ponto; um base64 de JSON solto, como o do link da Gupy, não conta), e-mail (`[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z.]{2,}`, salvo `@exemplo.invalid`) e telefone brasileiro escrito com separador (`(?<!\d)\(?\d{2}\)?[ .-]?9?\d{4}[ .-]\d{4}(?!\d)`, salvo `0000-0000`), e falha se achar. O padrão do telefone exige o separador antes dos 4 últimos dígitos: sem isso ele casaria com qualquer número de 10 ou 11 dígitos, como o `batch_id` `12043338771` de DOC-03. Telefone escrito sem separador nenhum escapa; é o preço de não reprovar todo número longo. O `.env.example` fica fora da busca de `postgres(ql)?://`, porque só tem marcadores como `<senha>`. Decorador Python (`@pytest.mark`) não casa, porque não tem parte local antes do `@`.

- **CQ-06-05** Os padrões da busca de segredos DEVEM ter teste próprio: casam com um celular com DDD entre parênteses, espaço e hífen, com um fixo com DDD, espaço e hífen, e com um e-mail de domínio `.com.br`; não casam com `12043338771`, `1204333877`, `2026-11-28`, `0000-0000`, `R$ 1.800-2.500` nem `@pytest.mark.parametrize`. Sabotagem: com o separador do telefone tornado opcional, o caso de 10 dígitos `1204333877` DEVE ficar vermelho (o de 11 dígitos não serve de prova: as bordas de dígito já o barram). Os casos que casam NÃO DEVEM aparecer escritos por inteiro em arquivo versionado, nem aqui, porque a própria busca os acharia: o teste os monta juntando pedaços que, sozinhos, não casam.

## 3. Login

| Passo | O que acontece |
|---|---|
| 1 | O `middleware.ts` recebe todo pedido; sem sessão, manda para `/entrar` |
| 2 | Em `/entrar`, o e-mail vai ao Supabase Auth, que manda o link mágico |
| 3 | Com sessão, o `middleware.ts` confere o e-mail contra `ALLOWED_EMAILS` |
| 4 | Fora da lista: «Este e-mail não tem acesso.» e nenhum dado |
| 5 | `/saude` confere também `MAINTAINER_EMAIL`; outro e-mail recebe 404 |

- **CQ-06-02** O cadastro aberto do Supabase Auth DEVE estar desligado («Allow new users to sign up» desligado); os dois usuários são criados à mão no painel.
- **CQ-06-03** A autorização DEVE acontecer no servidor (middleware e consulta), e não por esconder elementos da tela.

**E-mail do link mágico.** O e-mail padrão do Supabase «will refuse to deliver messages to addresses that are not part of the project's team» e manda 2 mensagens por hora (supabase.com/docs/guides/auth/auth-smtp, conferido 27/11). Em 30/11 o Renan pôs a usuária na equipe do projeto (AD-28), e o e-mail padrão passou a entregar para ela; o limite de 2 por hora vale para o projeto inteiro. Ela passa a ver o painel do Supabase com o papel dado no convite. Se o limite incomodar, a saída é SMTP próprio (Gmail com senha de app).

## 4. Variáveis

| Variável | Onde | Para quê |
|---|---|---|
| `DATABASE_URL` | GitHub Actions; `.env` | o coletor grava no banco |
| `ADZUNA_APP_ID`, `ADZUNA_APP_KEY` | GitHub Actions; `.env` | fonte Adzuna |
| `JOOBLE_KEY` | GitHub Actions; `.env` | fonte Jooble |
| `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY` | Vercel | o login no navegador |
| `SUPABASE_SERVICE_ROLE_KEY` | Vercel, só no servidor | ler `jobs`, `collector_runs`, as contagens de `raw_jobs` e o tamanho do banco pela função `db_size_bytes()` (DOC-05 §2; SP-05 §6) |
| `ALLOWED_EMAILS` | Vercel | lista de acesso, separada por vírgula |
| `MAINTAINER_EMAIL` | Vercel | dono de `/saude` |

- **CQ-06-04** `SUPABASE_SERVICE_ROLE_KEY` NÃO DEVE aparecer em código que roda no navegador (sem o prefixo `NEXT_PUBLIC_`).

## 5. O que este documento não cobre

Auditoria de acesso e LGPD de titulares: o sistema não guarda dado de candidato nem de usuário além dos dois e-mails.

## 6. Pendências

Nenhuma (a EA-03 fechou como EF-13).

## 7. Índice das cláusulas

CQ-06-01 a CQ-06-05.
