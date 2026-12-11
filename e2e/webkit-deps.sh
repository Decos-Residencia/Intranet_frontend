#!/usr/bin/env bash
# Bibliotecas do WebKit (Safari) do Playwright sem sudo, para WSL/Ubuntu 24.04.
# Baixa os .deb com "apt-get download" (não precisa de root) e os dois que o 24.04 não tem pelo Launchpad,
# extrai e copia para minibrowser-*/sys/lib, pasta que o próprio WebKit do Playwright põe no LD_LIBRARY_PATH.
# O conftest.py liga GST_PLUGIN_PATH e GIO_EXTRA_MODULES (TLS: sem ele o WebKit não abre HTTPS e a CDN não carrega).
# Com sudo, o caminho oficial é: sudo .venv/bin/playwright install-deps webkit
set -euo pipefail

WEBKIT="$(ls -d "$HOME"/.cache/ms-playwright/webkit-*/ 2>/dev/null | sort -V | tail -1)"
[ -n "$WEBKIT" ] || { echo "WebKit do Playwright não instalado: .venv/bin/playwright install webkit"; exit 1; }
TRAB="$(mktemp -d)"
trap 'rm -rf -- "${TRAB:?}"' EXIT
mkdir -p "$TRAB/debs" "$TRAB/raiz"
cd "$TRAB/debs"

PACOTES=(libavif16 libenchant-2-2 libevent-2.1-7t64 libflite1 libgraphene-1.0-0 libgstreamer-plugins-base1.0-0
  libgstreamer-gl1.0-0 libgstreamer-plugins-bad1.0-0 libgtk-4-1 libhyphen0 libmanette-0.2-0 libopus0 libsecret-1-0
  libsoup-3.0-0 libsvtav1enc1d1 libdav1d7 libevdev2 libgav1-1 libgudev-1.0-0 liborc-0.4-0t64 librav1e0 libyuv0 libaom3
  libwoff1 libharfbuzz-icu0 libwebpdemux2 libgstreamer1.0-0 libx264-164 libvpx9 libabsl20220623t64 libnice10 libva-drm2
  libva2 libxkbcommon-x11-0 gstreamer1.0-libav gstreamer1.0-plugins-base gstreamer1.0-plugins-good gstreamer1.0-plugins-bad
  libavcodec60 libavformat60 libavfilter9 libavutil58 libswresample4 libswscale7 glib-networking glib-networking-common
  libproxy1v5)
for p in "${PACOTES[@]}"; do
  apt-get download "$p" >/dev/null 2>&1 || echo "aviso: não baixou $p"
done
for f in libjxl0.8_0.8.2-3ubuntu1_amd64.deb libbacktrace0_0.1-4build1_amd64.deb; do
  curl -fsSL -o "$f" "https://launchpad.net/ubuntu/+archive/primary/+files/$f" || echo "aviso: não baixou $f"
done
for f in *.deb; do dpkg-deb -x "$f" "$TRAB/raiz"; done

for m in minibrowser-wpe minibrowser-gtk; do
  mkdir -p "$WEBKIT/$m/sys/lib"
  cp -a --update=none "$TRAB/raiz/usr/lib/x86_64-linux-gnu/." "$WEBKIT/$m/sys/lib/"
done

FALTAM=$(for m in minibrowser-wpe; do for f in "$WEBKIT/$m"/bin/* "$WEBKIT/$m"/lib/*.so*; do
  LD_LIBRARY_PATH="$WEBKIT/$m/lib:$WEBKIT/$m/sys/lib" ldd "$f" 2>/dev/null | grep "not found" || true; done; done | sort -u)
if [ -n "$FALTAM" ]; then echo "Ainda faltam:"; echo "$FALTAM"; exit 1; fi
echo "WebKit pronto ($WEBKIT). Rode: .venv/bin/pytest --navegador=webkit"
