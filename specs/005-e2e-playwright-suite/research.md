# Research: Suíte E2E do frontend

## R1. Linguagem e executor

- **Decision**: Playwright para Python 1.60 + pytest 9, sem `pytest-playwright`.
- **Rationale**: o frontend é JavaScript puro servido estático, sem Node nem `package.json`; adicionar Node só para testes cria uma segunda cadeia de ferramentas. O backend já usa pytest e Python 3.12. As fixtures do `pytest-playwright` são poucas e fáceis de escrever; sem o plugin, o controle de contexto (desktop/celular, perfil) e do relatório fica num lugar só.
- **Alternatives considered**: `@playwright/test` em Node (melhor relatório HTML pronto, mas exige `package.json` e Node no time); `pytest-playwright` (fixtures prontas, mas conflita com o observador de erros e o relatório por parte); Selenium (mais lento e sem esperas automáticas).

## R2. Dados de teste e isolamento

- **Decision**: o ADMIN vem do seed (`SEED_ADMIN_EMAIL`/`SEED_ADMIN_PASSWORD` do `.env`). Cada parte cria o próprio colaborador por `POST /usuarios` com senha forte e e-mail `e2e-pN-<uuid8>@example.com`, e troca a senha temporária por `POST /auth/change-password` antes de abrir o navegador. Conteúdo criado (avisos, eventos, tarefas, chamados) leva o prefixo `E2E <uuid8>`.
- **Rationale**: as partes rodam em qualquer ordem e mais de uma vez no mesmo banco (Edge Case 1). Usuários de demonstração do `seed_demo` têm senha aleatória e são compartilhados; mexer neles quebra a reexecução.
- **Alternatives considered**: recriar o banco antes de cada parte (2–3 min a mais por parte, estoura SC-002); transações revertidas (impossível através da API HTTP).

## R3. Ambiente local

- **Decision**: `e2e/ambiente.sh` com `up` (initdb em `${TMPDIR}/intranet-e2e/pg` se não existir, Postgres em 127.0.0.1:5433, role `decos_dev`, `python -m app.database.bootstrap`, `python -m app.database.seed_demo`, `uvicorn` na 8000, `python -m http.server` na 5500), `down` e `status`. O caminho do backend vem de `INTRANET_BACKEND` (padrão `../Intranet_backend`).
- **Rationale**: é a receita que já funcionou nesta máquina (sem sudo/docker); o `.env` de desenvolvimento já aponta para 5433 e o CORS para `localhost:5500`.
- **Alternatives considered**: docker-compose (sem docker no WSL do time); banco de teste do backend `postgres-test` (precisa do truque de `/etc/hosts` com `unshare`, frágil).

## R4. Login pela tela

- **Decision**: `entrar()` abre `#/dashboard`, muda o hash para `#/login` e preenche o formulário; testes que não testam o login injetam a sessão pela API no `localStorage` para economizar tempo.
- **Rationale**: abrir `#/login` direto numa aba nova cai no Início de propósito (`src/app/store.js:198`). Achado da primeira rodada.
- **Alternatives considered**: clicar em "Entrar" no topo (muda entre desktop e celular, mais frágil).

## R5. Observação de erros

- **Decision**: fixture `pagina` liga `pageerror`, `console` (tipo `error`) e `response` (status ≥ 500 vindo da API); no teardown, o teste falha listando o que apareceu. Permitidos: o aviso do Tailwind CDN (`warning`, não erro) e 404 de `favicon`. Texto quebrado (`undefined`, `NaN`, `[object Object]`) é checado nas visitas de tela.
- **Rationale**: FR-005 em todas as telas sem repetir código em cada teste.

## R6. Recuperação de senha sem Supabase

- **Decision**: cobrir (a) envio do pedido em "Esqueci minha senha" e a mensagem neutra da resposta; (b) link sem token ou com token inválido mostra "link inválido"; (c) regras e bloqueios da tela de nova senha; (d) sucesso com `page.route` devolvendo 200 em `/auth/reset-password`, para conferir só o comportamento do front (limpa o campo, vai para o login). O sucesso real fica registrado como **não coberto localmente**.
- **Rationale**: `app/services/recuperacao_senha.py` só troca a senha com a prova do Supabase Auth, que não existe no ambiente local.

## R7. Contraste no tema escuro

- **Decision**: em cada tela, com o tema escuro ligado, calcular no navegador a razão de contraste (fórmula WCAG) entre a cor do texto e a cor de fundo efetiva dos títulos (`h1`–`h3`) e parágrafos visíveis da área principal; falha abaixo de 4,5:1 (3:1 para texto grande).
- **Rationale**: atende SC/US8 sem biblioteca extra; o axe-core via CDN dependeria de rede.

## R8. Instabilidade e defeitos

- **Decision**: hook `pytest_runtest_makereport` refaz uma vez o teste que falhou; se passar, entra como **instável** no relatório; se falhar de novo, entra como **falhou** com captura de tela, e a pessoa abre um registro em `defeitos.md` depois de conferir que a causa é do produto.
- **Rationale**: FR-011 e SC-003 sem o plugin `pytest-rerunfailures`.
