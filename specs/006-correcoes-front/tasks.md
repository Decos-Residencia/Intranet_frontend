---
description: "Tarefas da spec 006 — correções do frontend e rodada ampliada"
---

# Tasks: Correções do frontend e rodada ampliada de testes

**Input**: `specs/006-correcoes-front/` (spec.md, plan.md, research.md, data-model.md, contracts/, quickstart.md)

**Tests**: pedidos na spec (FR-005 a FR-011): cada correção tira o `xfail` estrito do teste do defeito; as partes 9–12 são entregas da US5.

**Organização**: por história; caminhos relativos à raiz do `Intranet_frontend`.

## Format: `[ID] [P?] [Story] Description`

---

## Phase 1: Setup

- [X] T001 Criar o branch `006-correcoes-front` sobre `005-e2e-playwright-suite` e a spec em `specs/006-correcoes-front/`
- [X] T002 [P] Instalar `axe-playwright-python` e `pillow` em `e2e/.venv` e acrescentar a `e2e/requirements.txt`
- [X] T003 [P] Instalar Firefox e WebKit do Playwright (`e2e/.venv/bin/playwright install firefox webkit`)

---

## Phase 2: Foundational (antes de qualquer correção)

- [X] T004 Opção `--navegador=chromium|firefox|webkit` e iPhone 13 no WebKit em `e2e/conftest.py`; marcadores `parte9`–`parte12` em `e2e/pytest.ini`; regex de parte com 2 dígitos
- [X] T005 [P] `e2e/ambiente.sh`: servidores com `setsid … </dev/null` (não prendem o pipe de quem chama)
- [X] T006 [P] `e2e/webkit-deps.sh`: baixa os `.deb` do WebKit sem sudo (apt-get download + Launchpad para `libjxl0.8`/`libbacktrace0`), copia para `~/.cache/ms-playwright/webkit-*/minibrowser-*/sys/lib`; `e2e/conftest.py` já aponta `GST_PLUGIN_PATH`/`GIO_EXTRA_MODULES`
- [X] T007 Gravar a **referência visual** e o **retrato de estilo calculado** com a CDN, antes da troca: `e2e/visual/referencia/chromium/` (parte 12) e `e2e/visual/estilo-cdn.json` via `e2e/apoio/estilo.py` (35 telas × 3 perfis × desktop/celular × claro/escuro)

**Checkpoint**: suíte 1–12 roda nos 3 navegadores; referência visual e retrato de estilo gravados.

---

## Phase 3: US1 — Assumir chamado (P1) 🎯 MVP

- [X] T008 [US1] Criar `assumirChamado(id)` em `src/pages/admin/chamados/lista.js` (Services.chamados.assumir → toast "Chamado assumido" → reabre o painel com `abrirChamado(id)` → recarrega a fila; erro do servidor vira toast) e exportar em `PagesAdmin`
- [X] T009 [US1] Tirar o `xfail` de `test_admin_assume_chamado` em `e2e/tests/test_p6_chamados.py`, conferir o responsável no painel e na fila; marcar D-002 como corrigido em `specs/005-e2e-playwright-suite/defeitos.md`

---

## Phase 4: US6 — CSS próprio e abertura mais rápida (P1)

- [X] T010 [US6] Criar `tailwind.config.js` com a configuração do `index.html` (darkMode class, cores wine/crimson, fonte) e `content: ["./index.html", "./src/**/*.js"]`
- [X] T011 [US6] Criar `scripts/gerar-css.sh` (`npx --yes tailwindcss@3.4.16 -c tailwind.config.js -i scripts/tailwind-entrada.css -o assets/css/tailwind.css --minify`) e `scripts/tailwind-entrada.css` (`@tailwind base; @tailwind components; @tailwind utilities;`); gerar `assets/css/tailwind.css`
- [X] T012 [US6] Em `index.html`, trocar o `<script>` da CDN e o `tailwind.config` inline por `<link rel="stylesheet" href="/assets/css/tailwind.css">` antes dos estilos do projeto
- [X] T013 [US6] Comparar o estilo calculado com `e2e/visual/estilo-cdn.json` (T007): 0 diferenças; se houver, corrigir a configuração/safelist e regenerar
- [X] T014 [P] [US6] `vercel.json`: tirar `https://cdn.tailwindcss.com` do `script-src` da CSP
- [X] T015 [P] [US6] `loading="lazy"`/`decoding="async"` nas fotos fora da primeira tela (`src/shared/ui/helpers.js` foto padrão/avatar, cartões de avisos e eventos, slides do carrossel exceto o primeiro)
- [X] T016 [US6] `test_estilos_externos_fora_do_ar` passa; Lighthouse do Início visitante acima de 51 e primeira pintura ≤ 4 s; D-006 e D-007 atualizados em `defeitos.md`

---

## Phase 5: US2 — Listas grandes no celular (P2)

- [X] T017 [US2] Paginação compacta em `wireList` (`src/shared/lib/listas.js`): « Primeira · Anterior · Página X de Y · Próxima · Última », com `aria-current` e contêiner `flex-wrap`
- [X] T018 [US2] Tirar o `xfail` de `test_paginacao_cabe_no_celular` (`e2e/tests/test_p8_qualidade.py`), testar também 360 px e navegar até a última página; remover a exceção `so_paginacao` da varredura; D-005 corrigido

---

## Phase 6: US7 — Cartão de eventos no celular (P2)

- [X] T019 [US7] `src/styles/pages/dashboard.css` (≤ 640 px): `.ev-slide` com altura pelo conteúdo (mín. 320 px), legenda no fluxo com espaço para a data, controles do carrossel à esquerda (longe do botão flutuante)
- [X] T020 [US7] `test_nada_cortado` (parte 12) passa em 360/390/412 px; teste novo de botão flutuante não cobrir controles do carrossel; D-008 e D-012 corrigidos

---

## Phase 7: US3 — Sessão corrompida (P3)

- [X] T021 [US3] `refreshSession()` em `src/services/api.js`: 4xx do `/auth/refresh` vira `ApiError("Sessão expirada. Faça login novamente.", 401)`
- [X] T022 [US3] Tirar o `xfail` de `test_refresh_mal_formado_volta_a_visitante` (`e2e/tests/test_p2_autenticacao.py`) e conferir que API fora do ar continua na tela de conexão (`test_api_fora_do_ar_e_volta`); D-001 corrigido

---

## Phase 8: US4 + US9 — Acessibilidade (P3)

- [X] T023 [P] [US4] `aria-label` nos 9 campos de busca: `src/shared/layout/topbar.js`, `src/pages/faq/faq.js`, `src/pages/documentos/central.js`, `src/pages/admin/{usuarios/usuarios,chamados/lista,eventos/lista,noticias/lista,documentos/lista,faqs/faqs,auditoria/auditoria}.js`
- [X] T024 [P] [US9] `aria-label` começando pelo texto visível em `src/shared/layout/topbar.js` (link do perfil) e `src/pages/admin/acessos/acessos.js` ("Editar acesso do perfil …")
- [X] T025 [P] [US9] Botões de mostrar senha com `right-1.5 p-1.5 rounded-md` em `src/pages/trocar-senha/trocar-senha.js`
- [X] T026 [US4] Tirar o `xfail` de `test_buscas_tem_rotulo`; parte 9 (axe) com 0 violações sérias/críticas nos 3 perfis e 2 temas; D-003, D-009, D-010 corrigidos

---

## Phase 9: US8 — Validação igual em todos os navegadores (P3)

- [X] T027 [US8] `Lib.validarFormulario(form)` em `src/shared/lib/listas.js` conforme `contracts/mensagens-validacao.md`
- [X] T028 [US8] Chamar antes do envio em `App.submitPanelForm` (`src/features/formularios-painel.js`) e com `novalidate` nos formulários de painel, para o comportamento ser o mesmo nos 3 navegadores
- [X] T029 [US8] `test_formulario_de_chamado_barra_campos_invalidos` passa no WebKit e confere a mensagem em português; D-011 corrigido

---

## Phase 10: US5 — Rodada ampliada final (P2)

- [X] T030 [P] [US5] `e2e/lighthouse.sh` (perfil com sessão + telas públicas e logadas; JSON e resumo em `e2e/relatorios/lighthouse/`)
- [X] T031 [US5] Rodar partes 1–12 no Chromium (exploratório com 2 000 ações por perfil), Firefox e WebKit; Lighthouse; registrar qualquer defeito novo (D-013…) e corrigir os de frontend com severidade ≥ média
- [X] T035 [US5] D-017: texto ampliado sem rolagem lateral (`src/styles/base/acessibilidade.css`) + `test_texto_ampliado_sem_rolagem_lateral` (parte 8); o exploratório passa a restaurar as preferências da conta e a suíte recusa começar com a conta ADMIN alterada; D-018 (`.search-box input{min-width:0}`)
- [X] T036 [US5] Rodada Firefox/WebKit após D-017/D-018: D-019 (`gap-x-2` no cabeçalho do dia em `src/pages/agenda/agenda.js`); comparação CSS estático × CDN com movimento reduzido (o carrossel trocava de slide em momentos diferentes); referências visuais do Firefox e do WebKit refeitas
- [ ] T032 [US5] Aprovar a referência visual final (após as correções visuais D-008/D-012/D-005) com o responsável

---

## Phase 11: Polish

- [X] T033 [P] Atualizar `e2e/README.md` (partes 9–12, `--navegador`, `webkit-deps.sh`, `lighthouse.sh`, aprovação visual) e `specs/006-correcoes-front/quickstart.md`
- [X] T034 Suíte inteira 3× no Chromium sem instabilidade; 0 falhas e só o D-004 como defeito conhecido (SC-001)

---

## Dependencies & Execution Order

- T007 (referência e retrato com a CDN) **antes** de T010–T013 e de qualquer mudança visual (T017, T019).
- US1, US3, US4/US9, US8 são independentes entre si; US6 antes de US5 final; US2 e US7 antes de T032.

## Parallel Example

```text
T014, T015 em paralelo depois de T012; T023, T024, T025 em paralelo (arquivos diferentes).
```

## Implementation Strategy

1. Base (T004–T007) → MVP US1 (D-002, o defeito alto).
2. US6 (D-006/D-007) com prova de estilo idêntico.
3. US2, US7, US3, US4/US9, US8.
4. Rodada ampliada final (US5) e polimento.
