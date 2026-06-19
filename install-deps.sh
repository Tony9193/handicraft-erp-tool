#!/usr/bin/env bash
# 手工艺者出单 ERP 一键安装依赖脚本 (macOS / Linux)
# 用法: ./install-deps.sh

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REQUIREMENTS="$SCRIPT_DIR/backend/requirements.txt"

echo "============================================"
echo "   手工艺者出单 ERP - 一键安装依赖"
echo "============================================"
echo ""

if [ ! -f "$REQUIREMENTS" ]; then
    echo "[错误] 未找到 backend/requirements.txt，请确认脚本位于项目根目录。"
    exit 1
fi

echo "[INFO] 正在安装后端依赖..."
if ! pip install -r "$REQUIREMENTS"; then
    echo ""
    echo "[错误] 依赖安装失败。常见原因：权限不足。"
    echo "[建议] 请尝试以下方式之一："
    echo "       1. 使用 sudo 运行：sudo ./install-deps.sh"
    echo "       2. 安装到用户目录：pip install --user -r backend/requirements.txt"
    exit 1
fi

echo ""
echo "[成功] 依赖安装完成！"
echo "[提示] 现在可以运行 ./start-erp.sh 启动系统（如可用）。"
