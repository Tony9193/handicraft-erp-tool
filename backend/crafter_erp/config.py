"""配置模块 — 数据库路径等全局配置。

后续可扩展为从环境变量 / .env 文件读取。
"""

import os
from pathlib import Path

# 数据库文件路径（SQLite，轻量化，后续可无缝切换 PostgreSQL / MySQL）
# 默认存放在项目 backend 目录下，方便调试。
_BACKEND_DIR = Path(__file__).resolve().parent.parent
DATABASE_URL = f"sqlite:///{_BACKEND_DIR / 'crafter_erp.db'}"

# 后端 API 端口：默认 8848，可通过环境变量 PORT 覆盖
API_PORT = int(os.environ.get("PORT", "8848"))
API_URL = f"http://localhost:{API_PORT}"

# 订单状态枚举
ORDER_STATUS = ("pending", "in_progress", "completed", "shipped", "cancelled")

# 步骤状态枚举
STEP_STATUS = ("pending", "in_progress", "completed", "skipped")

# 订单来源
ORDER_SOURCES = ("淘宝", "天猫", "闲鱼", "抖音", "小红书", "微信", "手动录入", "其他")

# 订单状态转换规则（状态机）
VALID_TRANSITIONS = {
    "pending": {"in_progress", "cancelled"},
    "in_progress": {"completed", "cancelled"},
    "completed": {"shipped"},
    "shipped": set(),
    "cancelled": set(),
}
