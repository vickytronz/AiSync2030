#!/usr/bin/env bash
# AiSync2030 - launch the auto-updating web app
# Usage: ./start_app.sh [port]     e.g. ./start_app.sh 8000
set -euo pipefail

BASE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="${PY:-python3.11}"
PORT="${1:-${PORT:-8000}}"

cd "$BASE"
echo "AiSync2030 web app -> http://localhost:$PORT"
echo "Press Ctrl+C to stop."
exec env PORT="$PORT" "$PY" app.py
