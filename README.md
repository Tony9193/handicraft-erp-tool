# 手工艺者出单 ERP

这是一个面向手工艺创作者的出单与生产管理系统，帮助你把订单、物料、生产步骤和交付提醒串成一套可用的轻量 ERP 流程。

## 项目亮点

- 订单管理：支持手动录入、批量导入与状态跟踪
- 制作流程：按品类模板拆解生产步骤，并推进下一步
- 物料库存：管理原料库存、剩余量与低库存提醒
- 可视化仪表盘：通过前端 HTML 页面查看订单、进度和统计信息
- 后端可扩展：当前以 FastAPI + SQLAlchemy 为核心，便于后续接入更多接口

## 快速开始

### Windows

- 双击运行安装脚本：
  - install-deps.bat
  - start-erp.bat
  - stop-erp.bat

### PowerShell

```powershell
./install-deps.ps1
./start-erp.ps1
```

### macOS / Linux

```bash
./install-deps.sh
./start-erp.sh
```

> 如果脚本不可执行，请先执行：`chmod +x install-deps.sh`

## 默认访问地址

- 前端页面：`http://localhost:8849/crafter-erp-ui.html`
- 后端 API：`http://localhost:8848`
- Swagger 文档：`http://localhost:8848/docs`

## 批量导入订单

1. 使用示例模板文件：[docs/order_import_template.csv](docs/order_import_template.csv)
2. 按下面字段整理数据：

```text
order_number,product_name,customer_name,customer_contact,quantity,source,due_date,selling_price,notes
```

3. 在前端页面中使用“批量导入”功能上传 CSV。
4. 也可以直接运行示例脚本：

```bash
python scripts/generate_sample_orders.py
python scripts/import_sample_csv.py
```

## 项目结构

```text
.
├── backend/                # FastAPI + SQLAlchemy 后端
├── crafter-erp-ui/         # 原生前端仪表盘
├── docs/                   # 示例模板与文档
├── scripts/                # 示例脚本
├── install-deps.*          # 依赖安装脚本
├── start-erp.*             # 启动脚本
└── stop-erp.*              # 停止脚本
```

## 技术栈

- 后端：FastAPI、Uvicorn、SQLAlchemy、Pydantic
- 数据库：SQLite（可扩展为 PostgreSQL/MySQL）
- 前端：原生 HTML/CSS/JavaScript、ECharts
- CLI：Typer、Rich

## 贡献指南

如需参与开发，请先阅读 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 许可证

本项目采用 MIT 许可证，详情见 [LICENSE](LICENSE)。
