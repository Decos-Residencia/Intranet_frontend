#!/usr/bin/env bash
# Ambiente local da suíte E2E: PostgreSQL descartável (5433), API (8000) e front estático (5500).
# Uso: ./ambiente.sh up | status | down [--apagar]
set -euo pipefail

AQUI="$(cd "$(dirname "$0")" && pwd)"
FRONT="$(cd "$AQUI/.." && pwd)"
BACKEND="$(cd "${INTRANET_BACKEND:-$FRONT/../Intranet_backend}" && pwd)"
BASE="${TMPDIR:-/tmp}/intranet-e2e"
PG_BIN="${PG_BIN:-$(ls -d /usr/lib/postgresql/*/bin 2>/dev/null | sort -V | tail -1)}"
PGDATA="$BASE/pg"
PY="$BACKEND/.venv/bin/python"

no_ar() { curl -sf -o /dev/null "$1"; }

up() {
  mkdir -p "$BASE"
  [ -x "$PY" ] || { echo "Backend sem .venv em $BACKEND (defina INTRANET_BACKEND)"; exit 1; }
  if [ ! -d "$PGDATA" ]; then
    "$PG_BIN/initdb" -D "$PGDATA" -U postgres --auth=trust -E UTF8 --locale=C.UTF-8 >/dev/null
    NOVO=1
  fi
  if ! "$PG_BIN/pg_ctl" -D "$PGDATA" status >/dev/null 2>&1; then
    # Sem socket unix: o caminho da pasta temporária pode passar do limite do sistema.
    "$PG_BIN/pg_ctl" -D "$PGDATA" -l "$BASE/pg.log" -o "-p 5433 -k '' -c listen_addresses=127.0.0.1" -w start >/dev/null
  fi
  if [ "${NOVO:-0}" = 1 ]; then
    "$PG_BIN/psql" -h 127.0.0.1 -p 5433 -U postgres -q \
      -c "CREATE ROLE decos_dev LOGIN PASSWORD 'decos_dev_local'" -c "CREATE DATABASE decos_dev OWNER decos_dev"
  fi
  (cd "$BACKEND" && "$PY" -m app.database.bootstrap >"$BASE/bootstrap.log" 2>&1 && "$PY" -m app.database.seed_demo >>"$BASE/bootstrap.log" 2>&1) \
    || { echo "Falha no bootstrap/seed: veja $BASE/bootstrap.log"; exit 1; }
  if ! no_ar http://127.0.0.1:8000/health; then
    # setsid + </dev/null: o servidor não segura o terminal nem um pipe de quem chamou (ex.: "./ambiente.sh up | tail").
    (cd "$BACKEND" && setsid nohup .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 >"$BASE/api.log" 2>&1 </dev/null & echo $! >"$BASE/api.pid")
  fi
  if ! no_ar http://127.0.0.1:5500/index.html; then
    (cd "$FRONT" && setsid nohup python3 -m http.server 5500 --bind 127.0.0.1 >"$BASE/front.log" 2>&1 </dev/null & echo $! >"$BASE/front.pid")
  fi
  for _ in $(seq 1 30); do no_ar http://127.0.0.1:8000/health && no_ar http://127.0.0.1:5500/index.html && break; sleep 1; done
  status
}

status() {
  "$PG_BIN/pg_ctl" -D "$PGDATA" status >/dev/null 2>&1 && echo "postgres  no ar (127.0.0.1:5433)" || echo "postgres  parado"
  no_ar http://127.0.0.1:8000/health && echo "api       no ar (http://localhost:8000)" || echo "api       parada"
  no_ar http://127.0.0.1:5500/index.html && echo "front     no ar (http://localhost:5500)" || echo "front     parado"
}

down() {
  for s in api front; do
    [ -f "$BASE/$s.pid" ] && kill "$(cat "$BASE/$s.pid")" 2>/dev/null || true
    rm -f "$BASE/$s.pid"
  done
  "$PG_BIN/pg_ctl" -D "$PGDATA" status >/dev/null 2>&1 && "$PG_BIN/pg_ctl" -D "$PGDATA" -w stop >/dev/null || true
  [ "${1:-}" = "--apagar" ] && rm -rf "$BASE" && echo "banco apagado"
  status
}

case "${1:-}" in
  up) up ;;
  status) status ;;
  down) shift; down "${1:-}" ;;
  *) echo "Uso: $0 up | status | down [--apagar]"; exit 2 ;;
esac
