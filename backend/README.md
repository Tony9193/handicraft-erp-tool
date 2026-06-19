# 后端说明

后端目录包含 ERP 的核心业务逻辑与数据访问层。

## 目录结构

```text
backend/
├── crafter_erp/
│   ├── api/            # FastAPI 路由
│   ├── cli/            # CLI 命令
│   ├── services/       # 业务逻辑层
│   ├── models.py       # 数据库模型
│   ├── schemas.py      # Pydantic 模型
│   └── database.py     # 数据库连接
├── requirements.txt
└── README.md
```

## 本地开发

```bash
cd backend
pip install -r requirements.txt
python -m crafter_erp.cli.app --help
```

## 常用命令

```bash
python -m crafter_erp.cli.app demo
python -m crafter_erp.cli.app db init
python -m crafter_erp.cli.app material list
python -m crafter_erp.cli.app order list
```

## 说明

- 业务规则集中在 service 层，CLI 与未来的 API 层共享它。
- 默认使用 SQLite，便于本地开发与演示。
- 需要扩展数据库时，可在配置文件中切换到 PostgreSQL 或 MySQL。
