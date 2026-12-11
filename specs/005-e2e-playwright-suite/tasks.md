---
description: "Tarefas da suíte E2E do frontend (005)"
---

# Tasks: Suíte E2E rigorosa do frontend, separada por partes

**Input**: `specs/005-e2e-playwright-suite/` (spec.md, plan.md, research.md, data-model.md, contracts/execucao.md, quickstart.md)

**Tests**: a feature É a suíte de testes; cada tarefa de história escreve os cenários de aceitação daquela parte.

**Organização**: uma fase por parte (US1–US8). Caminhos relativos à raiz do `Intranet_frontend`.

## Format: `[ID] [P?] [Story] Description`

---

## Phase 1: Setup

- [X] T001 Criar `e2e/` com `requirements.txt` (playwright==1.60.0, pytest==9.1.1), `pytest.ini` (testpaths=tests, marcadores parte1..parte8, `-p no:cacheprovider`) e entrada `e2e/relatorios/` e `e2e/.venv/` no `.gitignore`
- [X] T002 [P] Criar `e2e/ambiente.sh` com `up` (initdb em `${TMPDIR:-/tmp}/intranet-e2e/pg` se faltar, Postgres 127.0.0.1:5433, role/db `decos_dev`, `bootstrap`, `seed_demo`, uvicorn 8000, http.server 5500, PIDs em arquivo), `status` e `down [--apagar]`, lendo `INTRANET_BACKEND`
- [X] T003 [P] Criar `e2e/.venv` e instalar dependências; confirmar `playwright` com Chromium

---

## Phase 2: Foundational (bloqueia todas as partes)

- [X] T004 Criar `e2e/apoio/api.py`: cliente HTTP (urllib) com `login`, `get/post/put/delete`, `criar_colaborador(parte)` (POST /usuarios + troca de senha temporária via /auth/change-password), `ativar_funcionalidade`, utilitário `unico()`; recusa URL que não seja localhost
- [X] T005 [P] Criar `e2e/apoio/telas.py`: `ir(pagina, rota)` esperando sair do "Carregando", `abrir_login`, `entrar`, `entrar_por_api` (injeta sessão no localStorage), `sair`, `toast`, `painel_aberto`, `ROTAS_PUBLICAS`, `ROTAS_COLABORADOR`, `ROTAS_ADMIN`, `texto_quebrado(pagina)`
- [X] T006 [P] Criar `e2e/apoio/senha.py`: casos de senha (fracas e fortes) e `veredito_backend(senha)` chamando `validate_password` do backend com o Python do `.venv` do backend
- [X] T007 Criar `e2e/conftest.py`: configuração (env + `.env` do backend), checagem de ambiente no início (API e front no ar, senão `pytest.exit`), fixtures `navegador` (sessão), `admin_api`, `colaborador` (por módulo), `pagina` / `pagina_celular` com observador de `pageerror`, `console.error` e 5xx que falha o teste no teardown, captura de tela em falha, nova tentativa única com veredito `instavel`, e relatório por parte (`resumo.md`, `parteN.md`, `resultado.json`) em `pytest_sessionfinish`

**Checkpoint**: `pytest --collect-only` funciona e um teste vazio gera o relatório.

---

## Phase 3: US1 — Visitante e guarda de rotas (P1) 🎯 MVP

**Independent Test**: `pytest -m parte1`

- [X] T008 [US1] Em `e2e/tests/test_p1_visitante.py`: cada rota pública abre sem erro e sem texto quebrado (desktop e celular) — US1.1
- [X] T009 [US1] No mesmo arquivo: cada rota privada e de admin devolve o visitante ao Início com o aviso de colaboradores — US1.2
- [X] T010 [US1] No mesmo arquivo: "Entrar" leva ao formulário; `#/login` direto numa aba nova cai no Início — US1.3

---

## Phase 4: US2 — Autenticação e senha forte (P1)

**Independent Test**: `pytest -m parte2`

- [X] T011 [US2] Em `e2e/tests/test_p2_autenticacao.py`: login certo, senha errada recusada com mensagem, logout volta a visitante — US2.1, US2.6
- [X] T012 [US2] Refresh token: access token inválido no localStorage é renovado sozinho; refresh inválido derruba para visitante com aviso — US2.2
- [X] T013 [US2] Senha temporária: só `#/trocar-senha` abre até a troca; outras rotas voltam para lá — US2.3
- [X] T014 [US2] Regras de senha nas 3 telas (painel do ADMIN, trocar senha, redefinir por e-mail): regras ficam verdes, fracas são barradas com o que falta, e o veredito do front bate com `validate_password` em todos os casos de `apoio/senha.py` — US2.4, FR-007
- [X] T015 [US2] Recuperação: pedido em "Esqueci minha senha" mostra resposta neutra; link sem token/ inválido mostra erro; sucesso simulado (route 200) limpa e vai ao login — US2.5

---

## Phase 5: US3 — Navegação e permissões por perfil (P1)

**Independent Test**: `pytest -m parte3`

- [X] T016 [US3] Em `e2e/tests/test_p3_permissoes.py`: ADMIN abre todas as rotas de `ROTAS_ADMIN` — US3.1
- [X] T017 [US3] Colaborador: cada rota de gestão volta ao Início com "Acesso restrito"; menu não mostra links de gestão — US3.2
- [X] T018 [US3] Funcionalidade desligada (ex.: vagas) para COLABORADOR some do menu e a rota avisa "desativada"; religar devolve; sempre religa no teardown — US3.3

---

## Phase 6: US4 — Conteúdo (P2)

**Independent Test**: `pytest -m parte4`

- [X] T019 [US4] Em `e2e/tests/test_p4_conteudo.py`: aviso não lido vira lido após abrir o detalhe — US4.1
- [X] T020 [US4] Evento com inscrição pela intranet: inscrever e cancelar, botão acompanha — US4.2
- [X] T021 [US4] FAQ busca filtra; diretório agrupado por setor; aniversariantes e documentos abrem — US4.3, US4.4

---

## Phase 7: US5 — Área pessoal (P2)

**Independent Test**: `pytest -m parte5`

- [X] T022 [US5] Em `e2e/tests/test_p5_area_pessoal.py`: agenda criar, editar, concluir, excluir — US5.2
- [X] T023 [US5] Meu painel: checkbox conclui, barra e frase de pendências mudam, persiste ao recarregar; desmarcar volta — US5.1
- [X] T024 [US5] Tema escuro persiste após recarregar; perfil abre com dados do usuário — US5.3
- [X] T025 [US5] Sino mostra notificação gerada (inscrição em evento) e marca como lida — US5.4

---

## Phase 8: US6 — Chamados (P2)

**Independent Test**: `pytest -m parte6`

- [X] T026 [US6] Em `e2e/tests/test_p6_chamados.py`: chamado de TI aparece em Meus chamados e na fila do ADMIN — US6.1
- [X] T027 [US6] ADMIN assume e muda status; colaborador vê o novo status — US6.2
- [X] T028 [US6] Evento adverso anônimo não aparece em Meus chamados; campos obrigatórios barram envio — US6.3, US6.4

---

## Phase 9: US7 — Administração (P3)

**Independent Test**: `pytest -m parte7`

- [X] T029 [US7] Em `e2e/tests/test_p7_administracao.py`: usuário criar, editar, desativar, reativar com selos certos — US7.1
- [X] T030 [US7] Aviso, evento e FAQ criados pelo ADMIN aparecem para o colaborador — US7.2
- [X] T031 [US7] Setor: ramal inválido barrado, válido salva — US7.3
- [X] T032 [US7] Indicadores e auditoria carregam; auditoria lista ações desta parte; acessos e funcionalidades abrem e salvam sem erro — US7.4

---

## Phase 10: US8 — Qualidade transversal (P3)

**Independent Test**: `pytest -m parte8`

- [X] T033 [US8] Em `e2e/tests/test_p8_qualidade.py`: todas as rotas (ADMIN e colaborador) × (desktop e celular) sem erro de JS, 5xx, texto quebrado; celular sem rolagem horizontal; captura de cada tela — US8.1
- [X] T034 [US8] Painel lateral: recebe foco, Esc fecha e devolve o foco — US8.2
- [X] T035 [US8] Todo campo visível de cada formulário tem nome acessível — US8.3
- [X] T036 [US8] Tema escuro: contraste ≥ 4,5:1 (3:1 texto grande) nos títulos e parágrafos da área principal — US8.4

---

## Phase 11: Polish

- [X] T037 [P] `e2e/README.md` conforme quickstart e contrato (FR-012)
- [X] T038 Rodar a suíte inteira 3 vezes; zerar instabilidade (SC-003) e conferir tempo (SC-002)
- [X] T039 Registrar em `specs/005-e2e-playwright-suite/defeitos.md` todo defeito reproduzido, com passos, esperado, obtido, severidade e captura (FR-010)

---

## Dependencies & Execution Order

- Setup (T001–T003) → Foundational (T004–T007) → partes US1–US8 em qualquer ordem → Polish.
- As partes não dependem umas das outras (cada uma cria os próprios dados).
- T014 depende de T006; T018 precisa religar a funcionalidade mesmo se falhar.

## Parallel Example

```text
T002, T003 em paralelo; T005, T006 em paralelo depois de T004.
Arquivos de parte (T008–T036) são independentes e podem ser escritos em paralelo.
```

## Implementation Strategy

1. MVP: Setup + Foundational + US1 → `pytest -m parte1` verde com relatório.
2. P1 restantes (US2, US3), depois P2 (US4–US6), depois P3 (US7, US8), rodando cada parte assim que fica pronta.
3. Polish: 3 execuções seguidas, README e registro de defeitos.
