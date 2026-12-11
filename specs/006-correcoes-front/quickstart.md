# Quickstart: spec 006

```bash
cd Intranet_frontend
scripts/gerar-css.sh                       # regenera assets/css/tailwind.css (precisa de Node)

cd e2e
./ambiente.sh up
.venv/bin/pytest                           # partes 1–12 no Chromium (exploratório: E2E_ACOES=2000 por perfil)
.venv/bin/pytest -m "not parte11" --navegador=firefox
./webkit-deps.sh                           # uma vez, sem sudo: bibliotecas do WebKit
.venv/bin/pytest -m "not parte11" --navegador=webkit   # Safari/iPhone
./lighthouse.sh                            # notas por tela em relatorios/lighthouse/
```

Aprovar uma mudança visual intencional: apague o PNG correspondente em `e2e/visual/referencia/<navegador>/` e rode a parte 12 de novo.
