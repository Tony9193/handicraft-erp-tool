"""FastAPI 主应用入口。

启动方式:
    python -m crafter_erp.api.main
    或
    uvicorn crafter_erp.api.main:app --reload --port 8848

API 文档:
    http://localhost:8848/docs
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from ..config import API_PORT
from ..database import init_db
from .routers import dashboard, orders, steps, materials, products, product_dashboard, export, notifications

# 初始化数据库表
init_db()

app = FastAPI(
    title="手工艺者出单 ERP API",
    description="面向手工艺创作者的出单全流程管理后端接口",
    version="0.1.0",
)

# CORS 配置：允许前端本地开发服务器访问
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境应限制为具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health_check():
    return {"status": "ok", "service": "crafter-erp-api"}


# 注册路由
app.include_router(dashboard.router, prefix="/api")
app.include_router(orders.router, prefix="/api")
app.include_router(steps.router, prefix="/api")
app.include_router(materials.router, prefix="/api")
app.include_router(products.router, prefix="/api")
app.include_router(product_dashboard.router, prefix="/api")
app.include_router(export.router, prefix="/api")
app.include_router(notifications.router, prefix="/api")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=API_PORT)
