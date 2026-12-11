#!/usr/bin/env bash
# Lighthouse (modo celular) nas telas principais, como visitante e como ADMIN. Resultado em relatorios/lighthouse/<data-hora>/.
# Precisa de Node (npx baixa o Lighthouse 12.6.1) e do ambiente no ar (./ambiente.sh up).
# Obs.: o servidor local não comprime nem usa HTTP/2; em produção (Vercel) o desempenho tende a ser melhor.
set -euo pipefail
cd "$(dirname "$0")"

SAIDA="relatorios/lighthouse/$(date +%Y-%m-%d_%H%M%S)"
mkdir -p "$SAIDA"
CHROME="$(ls -d "$HOME"/.cache/ms-playwright/chromium-*/chrome-linux*/chrome 2>/dev/null | sort -V | tail -1)"
PERFIL="$SAIDA/perfil-admin"
FRONT="${E2E_FRONT_URL:-http://localhost:5500/index.html}"

# Perfil do Chrome com a sessão do ADMIN já salva (as credenciais vêm do .env do backend, via conftest).
.venv/bin/python - "$PERFIL" <<'EOF'
import json, sys
sys.path.insert(0, ".")
import conftest as C
from apoio.api import Api
from playwright.sync_api import sync_playwright
adm = Api.entrar(C.API, C.ENV["SEED_ADMIN_EMAIL"], C.ENV["SEED_ADMIN_PASSWORD"])
with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(sys.argv[1], headless=True)
    pg = ctx.new_page()
    pg.goto(C.FRONT + "#/dashboard")
    pg.wait_for_timeout(1000)
    pg.evaluate("v => localStorage.setItem('decos_intranet_session', v)", json.dumps(
        {"accessToken": adm.tokens["access_token"], "refreshToken": adm.tokens["refresh_token"], "accessExpiresAt": 0}))
    ctx.close()
EOF

printf "%-28s %5s %5s %5s %5s %9s %9s\n" tela desemp acess boas seo FCP LCP | tee "$SAIDA/resumo.txt"
for alvo in "visitante dashboard" "visitante avisos" "visitante eventos" "visitante faq" "admin painel" "admin agenda" "admin admin/usuarios"; do
  set -- $alvo
  nome="${1}_${2//\//_}"
  extra=()
  [ "$1" = admin ] && extra=(--disable-storage-reset)
  # Perfil sempre explícito: no WSL o chrome-launcher criaria pastas "C:\Users\...\lighthouse.*" aqui dentro.
  perfil_tela="$PERFIL"
  [ "$1" = visitante ] && perfil_tela="$SAIDA/perfil-visitante" && rm -rf -- "$perfil_tela"
  flags="--headless=new --no-sandbox --user-data-dir=$perfil_tela"
  CHROME_PATH="$CHROME" npx --yes lighthouse@12.6.1 "$FRONT#/$2" --quiet --output=json --output-path="$SAIDA/$nome.json" \
    --only-categories=performance,accessibility,best-practices,seo --chrome-flags="$flags" "${extra[@]}" >/dev/null 2>&1 \
    || { echo "$nome: falhou" | tee -a "$SAIDA/resumo.txt"; continue; }
  python3 - "$SAIDA/$nome.json" "$nome" <<'EOF' | tee -a "$SAIDA/resumo.txt"
import json, sys
d = json.load(open(sys.argv[1])); c = d["categories"]; a = d["audits"]
nota = lambda k: round(c[k]["score"] * 100) if c[k]["score"] is not None else "-"
print(f"{sys.argv[2]:28s} {nota('performance'):>5} {nota('accessibility'):>5} {nota('best-practices'):>5} {nota('seo'):>5} "
      f"{a['first-contentful-paint']['displayValue']:>9} {a['largest-contentful-paint']['displayValue']:>9}")
EOF
done
rm -rf -- "${PERFIL:?}" "$SAIDA/perfil-visitante"
rm -rf -- ./C:\\Users\\*\\lighthouse.* 2>/dev/null || true  # sobra do chrome-launcher no WSL
echo "Relatórios: $SAIDA"
