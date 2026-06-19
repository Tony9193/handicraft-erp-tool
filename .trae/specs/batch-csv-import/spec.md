# 批量 CSV 订单导入 Spec

## Why

当前系统仅支持单条订单创建和 CLI 单条导入，无法快速处理来自淘宝、天猫、闲鱼、抖音、小红书、微信等多个渠道的大量订单。用户需要通过拖拽 CSV 文件的方式一次性批量导入订单，并复用现有的"批量导入"按钮入口，以提高数据录入效率。

## What Changes

### 后端
- 新增 `POST /api/orders/import-csv` 端点，接收 multipart/form-data 上传的 CSV 文件
- 新增 `OrderCsvImport` Service 方法，解析 CSV 并批量创建订单
- CSV 列支持：`order_number`, `product_name`/`product_id`, `customer_name`, `customer_contact`, `quantity`, `source`, `due_date`, `selling_price`, `notes`
- 导入结果返回：成功数量、失败数量、失败明细、库存预警汇总
- 订单号重复时自动跳过或覆盖（默认跳过并记录失败）
- 支持品类名称自动匹配 product_id（不区分大小写，支持模糊匹配）

### 前端
- 复用现有的"批量导入"按钮（`btn-import` 或订单视图中的批量导入入口）
- 点击后弹出 CSV 导入模态框，支持点击选择文件和拖拽上传
- 显示 CSV 格式说明和下载模板链接
- 上传后显示导入结果摘要（成功/失败/预警）
- 拖拽区域视觉反馈（dragover 高亮）

### 演示脚本
- 新增 `scripts/generate_sample_orders.py`：生成指定数量的示例订单 CSV 文件
- 新增 `scripts/import_sample_csv.py`：读取示例 CSV 并调用后端 API 批量导入（或 CLI 批量导入）
- 示例 CSV 包含多个品类、多个来源、不同数量和截止日期

### 文档
- 更新 README.md 的"批量导入"小节
- 提供 CSV 模板文件 `docs/order_import_template.csv`

## Impact

- Affected specs: 无
- Affected code:
  - 后端：`backend/crafter_erp/api/routers/orders.py`、`backend/crafter_erp/services/order_service.py`、`backend/crafter_erp/schemas.py`
  - 前端：`crafter-erp-ui/assets/app.js`、`crafter-erp-ui/crafter-erp-ui.html`
  - 新增：`scripts/generate_sample_orders.py`、`scripts/import_sample_csv.py`、`docs/order_import_template.csv`
  - 文档：`README.md`

## ADDED Requirements

### Requirement: 后端 CSV 批量导入 API
系统 SHALL 提供 `POST /api/orders/import-csv` 端点，接收 CSV 文件并批量创建订单。

#### Scenario: 正常导入
- **WHEN** 用户上传格式正确的 CSV 文件
- **THEN** 系统批量创建订单，返回成功数量、失败明细和库存预警

#### Scenario: 品类名称匹配
- **WHEN** CSV 中提供 `product_name` 而非 `product_id`
- **THEN** 系统自动查找匹配品类并创建订单

#### Scenario: 重复订单号
- **WHEN** CSV 中存在已存在的订单号
- **THEN** 默认跳过该条并记录失败原因，不中断其他订单导入

### Requirement: CSV 格式支持
系统 SHALL 支持以下 CSV 列（列名不区分大小写）：
- `order_number`（可选，为空则自动生成）
- `product_id` 或 `product_name`（至少一个）
- `customer_name`
- `customer_contact`（可选）
- `quantity`（默认 1）
- `source`（默认"CSV导入"）
- `due_date`（可选，格式 YYYY-MM-DD 或 YYYY-MM-DD HH:MM:SS）
- `selling_price`（可选）
- `notes`（可选）

#### Scenario: 最小 CSV
- **WHEN** CSV 只包含 `product_name` 和 `customer_name`
- **THEN** 系统以默认数量 1 创建订单

### Requirement: 前端拖拽上传
系统 SHALL 在批量导入模态框中支持拖拽 CSV 文件上传。

#### Scenario: 拖拽文件
- **WHEN** 用户将 CSV 文件拖入拖拽区域
- **THEN** 文件被选中，释放后自动解析并上传

#### Scenario: 视觉反馈
- **WHEN** 文件拖入拖拽区域时
- **THEN** 区域高亮显示，释放或离开恢复原状

### Requirement: 导入结果展示
系统 SHALL 在导入完成后显示结果摘要。

#### Scenario: 部分成功
- **WHEN** 部分订单导入失败
- **THEN** 显示成功数量、失败数量、失败原因列表

### Requirement: 演示脚本
系统 SHALL 提供生成示例 CSV 和批量导入的演示脚本。

#### Scenario: 生成示例数据
- **WHEN** 运行 `python scripts/generate_sample_orders.py`
- **THEN** 在 `scripts/` 目录生成 `sample_orders.csv`

#### Scenario: 演示导入
- **WHEN** 运行 `python scripts/import_sample_csv.py`
- **THEN** 将 sample_orders.csv 中的订单批量导入数据库

## MODIFIED Requirements

### Requirement: 复用批量导入按钮
现有的"批量导入"按钮 SHALL 打开 CSV 导入模态框，而不是原来的单条导入表单。

#### Scenario: 点击批量导入
- **WHEN** 用户点击"批量导入"按钮
- **THEN** 弹出 CSV 导入模态框（保留原单条导入作为 Tab 切换或独立按钮）

### Requirement: CSV 模板下载
系统 SHALL 提供 CSV 模板下载链接，方便用户按格式填写数据。

#### Scenario: 下载模板
- **WHEN** 用户点击"下载模板"
- **THEN** 浏览器下载 `order_import_template.csv`
