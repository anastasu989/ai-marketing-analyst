#!/usr/bin/env bash
# Dispatch the process type from the single image.
# Usage: entrypoint.sh <api|worker|scheduler|telegram>
set -euo pipefail

PROCESS="${1:-api}"

case "$PROCESS" in
  api)
    exec uvicorn app.main_api:app \
      --host "${API_HOST:-0.0.0.0}" \
      --port "${API_PORT:-8000}"
    ;;
  worker)
    exec python -m app.main_worker
    ;;
  scheduler)
    exec python -m app.main_scheduler
    ;;
  telegram)
    exec python -m app.main_telegram
    ;;
  *)
    echo "Unknown process type: '$PROCESS' (expected: api|worker|scheduler|telegram)" >&2
    exit 64
    ;;
esac
