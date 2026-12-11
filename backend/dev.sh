#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" &>/dev/null && pwd)
ROOT_DIR=$(cd -- "$SCRIPT_DIR/.." && pwd)
cd "$SCRIPT_DIR"

if [[ -x "$ROOT_DIR/.venv/bin/uvicorn" ]]; then
  UVICORN="$ROOT_DIR/.venv/bin/uvicorn"
elif [[ -x "$SCRIPT_DIR/.venv/bin/uvicorn" ]]; then
  UVICORN="$SCRIPT_DIR/.venv/bin/uvicorn"
else
  echo "No project venv found. Create one with Python 3.12:" >&2
  echo "  uv venv .venv --python 3.12 && uv pip install -r backend/requirements.txt" >&2
  exit 1
fi

KEY_FILE="${WEBUI_SECRET_KEY_FILE:-.webui_secret_key}"
WEBUI_SECRET_KEY_LENGTH="${WEBUI_SECRET_KEY_LENGTH:-24}"
if [[ -z "${WEBUI_SECRET_KEY:-}" && -z "${WEBUI_JWT_SECRET_KEY:-}" ]]; then
  if [[ ! -f "$KEY_FILE" ]]; then
    head -c "$WEBUI_SECRET_KEY_LENGTH" /dev/random | base64 > "$KEY_FILE"
  fi
  WEBUI_SECRET_KEY=$(cat "$KEY_FILE")
fi

export CORS_ALLOW_ORIGIN="http://localhost:6173;http://localhost:9090"
PORT="${PORT:-9090}"
exec env WEBUI_SECRET_KEY="${WEBUI_SECRET_KEY:-}" \
  "$UVICORN" open_webui.main:app \
  --port "$PORT" \
  --host 0.0.0.0 \
  --forwarded-allow-ips "${FORWARDED_ALLOW_IPS:-*}" \
  --ws-per-message-deflate "${UVICORN_WS_PER_MESSAGE_DEFLATE:-true}" \
  --reload
