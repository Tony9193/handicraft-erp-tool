#!/usr/bin/env bash
set -euo pipefail

PORT="${PORT:-8848}"
FRONTEND_PORT="${FRONTEND_PORT:-8849}"

pkill -f "crafter_erp.api.main" >/dev/null 2>&1 || true
pkill -f "http.server ${FRONTEND_PORT}" >/dev/null 2>&1 || true

if command -v lsof >/dev/null 2>&1; then
  lsof -ti tcp:"$PORT" | xargs -r kill >/dev/null 2>&1 || true
fi

echo "ERP 服务已停止。"
