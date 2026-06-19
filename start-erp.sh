#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$SCRIPT_DIR/backend"
FRONTEND_DIR="$SCRIPT_DIR/crafter-erp-ui"
PORT="${PORT:-8848}"
FRONTEND_PORT="${FRONTEND_PORT:-8849}"

if ! command -v python >/dev/null 2>&1; then
  echo "[错误] 未找到 Python，请先安装 Python 3.10+。"
  exit 1
fi

echo "============================================"
echo "   手工艺者出单 ERP - 启动服务"
echo "============================================"
echo ""

echo "[1/2] 启动后端服务..."
(
  cd "$BACKEND_DIR"
  PORT="$PORT" python -m crafter_erp.api.main > /tmp/crafter-erp-backend.log 2>&1
) &
BACKEND_PID=$!

sleep 3

echo "[2/2] 启动前端静态服务..."
(
  cd "$FRONTEND_DIR"
  python -m http.server "$FRONTEND_PORT" > /tmp/crafter-erp-frontend.log 2>&1
) &
FRONTEND_PID=$!

sleep 2

echo ""
echo "启动成功。"
echo "- 后端 API: http://localhost:${PORT}"
echo "- 前端页面: http://localhost:${FRONTEND_PORT}/crafter-erp-ui.html"
echo "- 后端日志: /tmp/crafter-erp-backend.log"
echo "- 前端日志: /tmp/crafter-erp-frontend.log"
echo "- 停止服务请运行: ./stop-erp.sh"

echo ""
echo "后台进程："
echo "  后端 PID=$BACKEND_PID"
echo "  前端 PID=$FRONTEND_PID"
