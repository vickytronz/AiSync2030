#!/usr/bin/env bash
# AiSync2030 - daily run entry point
# Usage: ./run_daily.sh [hours]   e.g. ./run_daily.sh 24
set -euo pipefail

BASE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HOURS="${1:-30}"
PY="${PY:-python3.11}"
LOG="$BASE/logs"

mkdir -p "$LOG"
cd "$BASE"

echo "================================================================" >> "$LOG/cron.log"
echo "[$(date -Is)] AiSync2030 daily run · window ${HOURS}h" >> "$LOG/cron.log"

"$PY" -m aisync2030 run --hours "$HOURS" >> "$LOG/cron.log" 2>&1 || {
  echo "[$(date -Is)] FAILED" >> "$LOG/cron.log"
  exit 1
}

echo "[$(date -Is)] OK" >> "$LOG/cron.log"
