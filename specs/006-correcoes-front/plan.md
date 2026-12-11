# Implementation Plan: Correções do frontend e rodada ampliada de testes

**Branch**: `006-correcoes-front` (frontend, empilhado sobre `005-e2e-playwright-suite`) | **Date**: 2026-12-04 | **Spec**: [spec.md](spec.md)

## Summary

Corrige os 11 defeitos de frontend do registro (`specs/005-e2e-playwright-suite/defeitos.md`: D-001 a D-003 e D-005 a D-012) sem mudar o backend (D-004 continua só registrado) e incorpora à suíte `e2e/` as partes 9 a 12 da rodada ampliada (axe-core, rede ruim, exploratório, visual), além da execução em Firefox e WebKit (Safari/iPhone) e do Lighthouse. Cada correção vira teste normal (o `xfail` estrito correspondente sai).

## Technical Context

**Language/Version**: JavaScript puro no navegador (SPA com hash router, `App`/`UI`/`Services`/`Lib`), CSS próprio em `src/styles/`; testes em Python 3.12 (Playwright 1.60 + pytest).

**Primary Dependencies**: Tailwind CSS 3.4.16 (hoje pela CDN "Play", passa a CSS gerado pela CLI da mesma versão); axe-core via `axe-playwright-python`; Pillow (comparação visual); Lighthouse 12.6.1 (Node 24, fora do repositório).

**Storage**: N/A (sem mudança de dados).

**Testing**: suíte `e2e/` (partes 1–12) em Chromium, Firefox e WebKit; Lighthouse nas telas principais.

**Target Platform**: navegadores modernos (Chrome/Edge, Firefox, Safari iOS), desktop e celular (360–412 px); hospedagem estática na Vercel.

**Project Type**: SPA estática sem etapa de build (o CSS do Tailwind gerado fica versionado).

**Performance Goals**: Lighthouse celular do Início (visitante) acima de 51 e primeira pintura pela metade de ~8 s (SC da US6); 0 texto cortado em 360/390/412 px.

**Constraints**: aparência idêntica antes e depois do CSS estático; WCAG 2.2 AA; nada de commit sem aprovação; sem sudo (WebKit com bibliotecas locais).

**Scale/Scope**: 35 rotas, 3 perfis (visitante, colaborador, ADMIN), 2 temas, 3 navegadores.

## Constitution Check

`.specify/memory/constitution.md` continua sem preencher; valem as regras dos planos 001–005:

| Regra | Como este plano cumpre |
|---|---|
| WCAG 2.2 AA | D-003, D-009, D-010 corrigidos; parte 9 (axe) exige 0 violações sérias/críticas |
| Segurança | CSP da Vercel perde `https://cdn.tailwindcss.com` em `script-src` (menos origem externa executando código) |
| Backend como autoridade | validações novas do front (D-011) só antecipam as do servidor, com os mesmos limites |
| Nada commitado sem conferência | commits só com aprovação; PR empilhado sobre a 005 |

Resultado: **PASSA** (antes e depois do desenho).

## Decisões

Detalhes em [research.md](research.md).

| Defeito | Correção |
|---|---|
| D-006 (CDN) + D-007 (desempenho) | `tailwind.config.js` com a configuração hoje embutida no `index.html`; `npx tailwindcss@3.4.16` gera `assets/css/tailwind.css` (minificado, versionado) a partir de `index.html` e `src/**/*.js`; `index.html` troca o `<script>` da CDN pelo `<link>`; `scripts/gerar-css.sh` regenera; CSP sem a CDN. Prova de equivalência: estilo calculado de todos os elementos das 35 telas igual com a CDN e com o CSS estático. Mais: `loading="lazy"`/`decoding="async"` nas fotos fora da primeira tela |
| D-002 | `assumirChamado(id)` em `src/pages/admin/chamados/lista.js` usando `Services.chamados.assumir`; toast, reabre o painel e recarrega a fila; exportado em `PagesAdmin` |
| D-005 | `wireList` (`src/shared/lib/listas.js`) passa a desenhar a paginação compacta "Anterior · 3 / 12 · Próximo" (igual às listas do servidor) com primeira/última; contêiner com `flex-wrap` |
| D-001 | `refreshSession()` (`src/services/api.js`) converte qualquer 4xx do `/auth/refresh` em `ApiError(…, 401)`; falha de rede continua status 0 (tela de conexão) |
| D-003 | `aria-label` nos 9 campos de busca |
| D-008 | no celular, `.ev-slide` deixa de ter altura fixa (`height:auto; min-height:320px`) e a legenda volta ao fluxo (`position:relative`) sobre a foto absoluta |
| D-012 | no celular, os controles do carrossel ficam à esquerda (longe do botão flutuante) |
| D-011 | `Lib.validarFormulario(form)` checa `required`/`minlength`/`maxlength`/`pattern` com mensagens em português antes do envio, usado no envio de formulários de painel |
| D-009 | `aria-label` começando pelo texto visível (perfil no topo, "Editar acesso") |
| D-010 | botão de mostrar senha com `p-1.5` como em redefinir-senha |

## Project Structure

### Documentation (this feature)

```text
specs/006-correcoes-front/
├── spec.md, plan.md, research.md, data-model.md, quickstart.md
├── contracts/mensagens-validacao.md   # textos de validação (D-011)
├── checklists/requirements.md
└── tasks.md                           # /speckit-tasks
```

### Source Code (repository root)

```text
Intranet_frontend/
├── index.html                       # CDN → <link> do CSS gerado; lazy nas fotos
├── tailwind.config.js               # novo (configuração que estava inline)
├── assets/css/tailwind.css          # novo, gerado e versionado
├── scripts/gerar-css.sh             # novo
├── vercel.json                      # CSP sem cdn.tailwindcss.com
├── src/services/api.js              # D-001
├── src/pages/admin/chamados/lista.js# D-002
├── src/shared/lib/listas.js         # D-005, D-011 (validarFormulario)
├── src/features/formularios-painel.js, src/app/actions.js  # D-011
├── src/styles/pages/dashboard.css   # D-008, D-012
├── src/shared/layout/topbar.js, src/pages/admin/acessos/acessos.js   # D-009
├── src/pages/trocar-senha/trocar-senha.js                            # D-010
├── src/shared/layout/topbar.js + 8 telas com busca                   # D-003
└── e2e/
    ├── conftest.py (--navegador, iPhone no WebKit), webkit-deps.sh (novo)
    ├── tests/test_p9_acessibilidade.py … test_p12_visual.py (novos)
    ├── visual/referencia/<navegador>/ (referência aprovada)
    └── lighthouse.sh (novo)
```

**Structure Decision**: tudo no repositório do frontend; o backend não muda.

## Complexity Tracking

Sem violações.
