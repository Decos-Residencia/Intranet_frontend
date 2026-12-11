#!/usr/bin/env bash
# Gera assets/css/tailwind.css (Tailwind 3.4.16, a mesma versão da antiga CDN) a partir de index.html e src/**/*.js.
# Rode depois de usar uma classe do Tailwind que ainda não aparecia no código, e versione o arquivo gerado.
set -euo pipefail
cd "$(dirname "$0")/.."
npx --yes tailwindcss@3.4.16 -c tailwind.config.js -i scripts/tailwind-entrada.css -o assets/css/tailwind.css --minify
echo "assets/css/tailwind.css: $(wc -c < assets/css/tailwind.css) bytes"
