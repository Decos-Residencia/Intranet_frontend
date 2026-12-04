# Implementation Plan: Suíte E2E rigorosa do frontend, separada por partes

**Branch**: `005-e2e-playwright-suite` (frontend, empilhado sobre `FX/bugs_visuais`) | **Date**: 2026-12-01 | **Spec**: [spec.md](spec.md)

## Summary

Suíte de testes de ponta a ponta com Playwright (Python) e pytest, versionada em `e2e/` no repositório do frontend. Ela é dividida em 8 partes, cada uma num arquivo e com um marcador próprio (`-m parte1` … `-m parte8`). Roda contra o backend real local (PostgreSQL descartável + `bootstrap` + `seed_demo`), cria os próprios usuários e dados pela API com nomes únicos e grava, por parte, um relatório (Markdown + JSON) e capturas de tela. Os defeitos reproduzidos vão para [defeitos.md](defeitos.md). O backend não muda.

## Technical Context

**Language/Version**: Python 3.12 (o mesmo do backend, que o time já usa)

**Primary Dependencies**: `playwright` 1.60 (Chromium), `pytest` 9. Sem plugins extras: fixtures, observador de erros e relatório ficam no `conftest.py`.

**Storage**: PostgreSQL 16 descartável (`initdb` em pasta temporária, porta 5433, o `DATABASE_URL` do `.env` de desenvolvimento)

**Testing**: pytest com marcadores por parte; relatório próprio gerado em `pytest_sessionfinish`

**Target Platform**: Linux/WSL do desenvolvedor; navegador Chromium headless em 1366×860 (desktop) e 412×860 (celular)

**Project Type**: suíte de testes E2E para uma SPA estática (JavaScript puro, hash router) servida em `http://localhost:5500`, API FastAPI em `http://localhost:8000`

**Performance Goals**: parte isolada < 5 min; suíte inteira < 20 min (SC-002)

**Constraints**: nenhuma espera de tempo fixo para decidir veredito (esperar por estado da tela); credenciais só do `.env`; nunca apontar para produção (a suíte recusa URL que não seja `localhost`/`127.0.0.1`); zero instabilidade em 3 execuções seguidas (SC-003)

**Scale/Scope**: 35 rotas, 2 perfis, 2 tamanhos de tela, 8 partes

## Constitution Check

`.specify/memory/constitution.md` ainda é o modelo sem preencher, então não há portões formais. Valem as regras que os planos 001–004 seguem:

| Regra | Como a suíte cumpre |
|---|---|
| WCAG 2.2 AA | Parte 8 verifica nome acessível dos campos, foco e Esc do painel, e contraste do texto principal no tema escuro |
| LGPD / segredos | Credenciais só do `.env`; relatórios não gravam senha nem token; usuários de teste usam `@example.com` |
| Nada commitado sem conferência | Implementação fica sem commit até o responsável aprovar |
| Backend como autoridade | Regras de senha conferidas contra `validate_password` do backend (FR-007) |

Resultado: **PASSA** (antes e depois do desenho).

## Decisões

Detalhes e alternativas em [research.md](research.md).

| Tema | Decisão |
|---|---|
| Ferramenta | Playwright para Python + pytest (o front não tem Node/`package.json`; o time já usa pytest no backend) |
| Isolamento | Cada parte cria o próprio colaborador pela API (`POST /usuarios` como ADMIN, perfil `COLABORADOR`, e-mail `e2e-<parte>-<uuid>@example.com`) e troca a senha temporária pela API antes de usar a tela |
| Ambiente | `e2e/ambiente.sh up|down|status` sobe e derruba Postgres, API e servidor estático; a suíte para no primeiro teste se a API ou o front não responderem |
| Observação de erros | Fixture `pagina` registra `pageerror`, `console.error` e respostas 5xx da API; todo teste falha se houver algum no final (exceto lista de permitidos documentada) |
| Recuperação de senha | Depende do Supabase, que não existe localmente: a suíte cobre o pedido ("Esqueci minha senha"), o link inválido e a tela de nova senha; o sucesso é simulado interceptando a resposta da API (só o comportamento do front) |
| Upload de documentos | Sem armazenamento local: só a tela e as validações do formulário |
| Relatório | `e2e/relatorios/<data-hora>/parteN.md` + `resultado.json` + `capturas/`; pasta fora do Git |
| Instabilidade | Falha é refeita uma vez na hora (`--reruns` próprio em `conftest.py`); se passar na segunda, o cenário é marcado **instável** no relatório e não vira defeito (FR-011) |

## Project Structure

### Documentation (this feature)

```text
specs/005-e2e-playwright-suite/
├── spec.md, plan.md, research.md, data-model.md, quickstart.md
├── contracts/execucao.md     # como rodar, marcadores, variáveis, formato do relatório
├── defeitos.md               # registro de defeitos reproduzidos (FR-010)
├── checklists/requirements.md
└── tasks.md                  # /speckit-tasks
```

### Source Code (repository root)

```text
Intranet_frontend/
└── e2e/
    ├── README.md               # FR-012
    ├── requirements.txt        # playwright, pytest
    ├── pytest.ini              # marcadores parte1..parte8, testpaths
    ├── ambiente.sh             # up | down | status (Postgres 5433, API 8000, front 5500)
    ├── conftest.py             # config, API, navegador, observador, relatório, nova tentativa
    ├── apoio/
    │   ├── api.py              # cliente da API (login, criar usuário, agenda, chamados…)
    │   ├── telas.py            # ir(), entrar(), sair(), toast(), painel(), rotas
    │   └── senha.py            # casos de senha + veredito do backend
    ├── tests/
    │   ├── test_p1_visitante.py
    │   ├── test_p2_autenticacao.py
    │   ├── test_p3_permissoes.py
    │   ├── test_p4_conteudo.py
    │   ├── test_p5_area_pessoal.py
    │   ├── test_p6_chamados.py
    │   ├── test_p7_administracao.py
    │   └── test_p8_qualidade.py
    └── relatorios/             # gerado, no .gitignore
```

**Structure Decision**: pasta `e2e/` isolada no repositório do frontend; nada em `src/` muda por causa da suíte. Correções de defeitos, se o responsável aprovar, vão em commits separados.

## Complexity Tracking

Sem violações.
