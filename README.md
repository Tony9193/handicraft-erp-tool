<img width="2500" height="1421" alt="屏幕截图 2026-06-20 003620" src="https://github.com/user-attachments/assets/3ea25fb6-beba-45c2-bbae-23f58defa10c" /><img width="2500" height="1421" alt="屏幕截图 2026-06-20 003620" src="https://github.com/user-attachments/assets/5d9446c2-5946-4d62-9f83-a501f9745060" /># 手工艺者出单 ERP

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

## 项目图片



<img width="2520" height="1396" alt="屏幕截图 2026-06-20 003550" src="https://github.com/user-attachments/assets/a3aa08aa-bfd1-481c-8b8c-de503c0691ef" />
<img width="2507" height="1395" alt="屏幕截图 2026-06-20 003543" src="https://github.com/user-attachments/assets/0add4181-1bf3-4573-94ba-4be932a2e125" />
<img width="2511" height="1394" alt="屏幕截图 2026-06-20 003536" src="https://github.com/user-attachments/assets/50c714a0-b0de-410e-8107-713eff13025e" />
<img width="2521" height="1410" alt="屏幕截图 2026-06-20 003531" src="https://github.com/user-attachments/assets/8946e7d6-379f-4d02-bbc1-8ff2a3cfa790" />
<img width="2515" height="1410" alt="屏幕截图 2026-06-20 003516" src="https://github.com/user-attachments/assets/c56d7aca-b213-4d82-8392-254bea9a52e3" />


## 许可证

本项目采用 [MIT + NO CLAUDE License (MITNC-1.0)](LICENSE)（`LicenseRef-MITNC-1.0`），详情见 [LICENSE](LICENSE)。
