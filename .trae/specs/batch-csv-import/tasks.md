# Tasks

- [x] Task 1: 后端 CSV 导入 Service 层实现
  - [x] SubTask 1.1: 在 `order_service.py` 新增 `import_csv()` 方法，解析 CSV 字符串/列表
  - [x] SubTask 1.2: 实现列名大小写不敏感映射
  - [x] SubTask 1.3: 实现品类名称到 product_id 的自动匹配
  - [x] SubTask 1.4: 实现日期和售价解析与默认值处理
  - [x] SubTask 1.5: 实现重复订单号跳过逻辑
  - [x] SubTask 1.6: 返回统一结果格式 `{success_count, failed_count, warnings, failures: [{row, reason}]}`
- [x] Task 2: 后端 CSV 导入 API 端点
  - [x] SubTask 2.1: 在 `orders.py` 新增 `POST /api/orders/import-csv` 端点
  - [x] SubTask 2.2: 使用 `UploadFile` 接收 CSV 文件
  - [x] SubTask 2.3: 设置文件大小限制（如 10MB）
  - [x] SubTask 2.4: 统一 ValueError 异常处理
- [x] Task 3: 前端 CSV 导入模态框
  - [x] SubTask 3.1: 在 `crafter-erp-ui.html` 新增/修改批量导入模态框，包含拖拽区域、文件选择、模板下载、结果展示
  - [x] SubTask 3.2: 拖拽区域支持 dragover/dragleave/drop 事件并添加视觉高亮
  - [x] SubTask 3.3: 显示 CSV 格式说明
  - [x] SubTask 3.4: 显示导入结果摘要
- [x] Task 4: 前端 CSV 上传逻辑
  - [x] SubTask 4.1: 在 `app.js` 绑定批量导入按钮打开 CSV 模态框
  - [x] SubTask 4.2: 实现文件选择和拖拽上传，构造 FormData
  - [x] SubTask 4.3: 调用 `POST /api/orders/import-csv`
  - [x] SubTask 4.4: 解析并展示导入结果
  - [x] SubTask 4.5: 导入成功后刷新订单列表
- [x] Task 5: 演示脚本
  - [x] SubTask 5.1: 创建 `scripts/generate_sample_orders.py`，生成包含多品类、多渠道的示例 CSV
  - [x] SubTask 5.2: 创建 `scripts/import_sample_csv.py`，调用后端 API 或 CLI 批量导入示例 CSV
- [x] Task 6: CSV 模板和文档
  - [x] SubTask 6.1: 创建 `docs/order_import_template.csv`
  - [x] SubTask 6.2: 更新 `README.md` 添加批量导入说明

## Task Dependencies

- Task 1 是 Task 2 的前置
- Task 2 是 Task 4 的前置
- Task 3 和 Task 4 可并行，但最好 3 先做
- Task 5 和 Task 6 可并行
