# Quickstart: suíte E2E

Pré-requisitos: PostgreSQL 16 (`/usr/lib/postgresql/16/bin`), Python 3.12, backend clonado ao lado do frontend com `.venv` e `.env` de desenvolvimento.

```bash
cd Intranet_frontend/e2e
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/playwright install chromium

./ambiente.sh up            # banco, API e front locais
.venv/bin/pytest -m parte1  # uma parte (≈1 min)
.venv/bin/pytest            # tudo
./ambiente.sh down
```

O relatório fica em `e2e/relatorios/<data-hora>/resumo.md`. Falhou algo? Abra a captura em `capturas/`, rode a parte de novo com `E2E_HEADED=1` e, se for do produto, registre em `specs/005-e2e-playwright-suite/defeitos.md`.
