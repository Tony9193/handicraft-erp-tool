# 第二轮缺陷修复与功能增强 Spec

## Why

上一轮已完成 Service 层重写、API 路由就绪、HTML 结构更新与启动脚本修复，但仍存在 5 个致命/高风险后端 bug（`has().name` 崩溃、缺失 `update()` 方法、CLI 返回值不匹配、事务回滚缺失、取消订单不回退库存）、12 处 N+1 查询、Schema 字段缺失；同时 `app.js` 仍是旧版（硬编码 API_BASE、旧响应格式、不支持新视图、无 CRUD 表单/搜索/分页/通知/Mermaid 渲染），`charts.js` 需更新。本轮目标：修复全部已知缺陷、重写前端 JS、补全新功能（成本分析、逾期高亮、批量操作、品类仪表盘流程图、看板增强）。

## What Changes

### 后端致命缺陷修复
- 修复 `product_dashboard.py` 与 `dashboard.py` 中 `Order.product.has().name` 无效语法崩溃，改为 JOIN 写法
- 在 `ProductService` 中新增 `update()` 方法（`products.py` 调用但缺失）
- 修复 `cli/order.py` 返回值类型不匹配（`create`/`import_order` 返回 dict、`list_all` 返回元组）
- `deps.py` 的 `get_db()` 增加异常时 `rollback()`

### 后端高风险缺陷修复
- `order_service.update_status()` 在订单转为 `cancelled` 时回退已分配物料库存
- `schemas.py` 补全 `MaterialOut.unit_price`、`OrderOut.due_date`/`selling_price`
- `orders.py` 订单详情响应补全 `product_id`

### 后端中低风险优化
- 修复 12 处 N+1 查询（`orders.py`、`export.py`、`notifications.py`、`dashboard.py` 使用 `selectinload`/`joinedload`）
- 输入验证增强：`StatusUpdate` 改为 `Literal`、`StockAdjust` delta 约束、`add_material` 校验 `quantity_per_unit > 0`
- 时间处理统一为本地时间：`_now_naive()` → `datetime.now()`，替换所有调用
- `notifications.py` 的 `tomorrow` 计算修正（`today + timedelta(days=1)` + `<` 比较）
- `order_service.py` 合并冗余 `flush()` 调用（3 次减为 1 次）
- `product_dashboard.py` 的 `func.iif()` 改为 `CASE WHEN` 兼容写法
- 各 Router 统一 `ValueError` 异常处理

### 前端 JS 全面重写
- **BREAKING**：`app.js` 全面重写（约 1200 行），不再兼容旧响应格式（数组 → `{items, total, page, page_size, total_pages}`）
- API_BASE 配置化（从 `document.documentElement.dataset.apiBase` 读取）
- `fetchJSON` 重构（先 `res.text()` 再 `JSON.parse()`）
- 全局 `showLoading`/`hideLoading` 加载状态
- 支持 8 个视图：dashboard、orders、steps、materials、products、product-dashboard、kanban、reports、settings
- 订单管理视图新增搜索/筛选/分页
- 品类仪表盘视图全新（统计卡片、Mermaid 流程图、ECharts 饼图、物料消耗汇总、最近订单）
- 看板视图全新（5 列：待开始/制作中/已完成/已发货/已取消）
- 通知系统全新（铃铛、未读数量、下拉面板、60 秒轮询）
- 系统设置视图全新（数据库状态、CSV 导出、品类管理）
- CRUD 表单全新（品类创建/编辑、物料创建、库存调整）
- `charts.js` 更新：API_BASE 配置化、新增 `initProductDashboardChart()`、错误处理统一

### 新功能增强
- 成本分析可视化：报表视图增加成本分析柱状图（`GET /api/dashboard/cost-analysis`）
- 逾期订单高亮：仪表盘增加逾期卡片（红色）、订单列表行高亮
- 批量操作：后端新增 `POST /api/orders/batch-status`，前端订单视图增加复选框 + 批量按钮
- 品类仪表盘流程图增强：Mermaid 节点按完成率着色、显示进度信息、切换时销毁旧 SVG
- 看板视图增强：卡片按截止日期排序、显示进度条、每列显示 WIP 数量徽章

## Impact

- Affected specs: 无（首轮 spec-driven 开发）
- Affected code:
  - 后端 Routers：`product_dashboard.py`、`dashboard.py`、`orders.py`、`materials.py`、`products.py`、`export.py`、`notifications.py`
  - 后端 Services：`product_service.py`、`order_service.py`
  - 后端基础：`deps.py`、`schemas.py`、`models.py`、`cli/order.py`
  - 前端：`crafter-erp-ui/assets/app.js`（重写）、`crafter-erp-ui/assets/charts.js`（重写）、`crafter-erp-ui/crafter-erp-ui.html`（修改）

## ADDED Requirements

### Requirement: 前端 API 基础设施
系统 SHALL 通过 `document.documentElement.dataset.apiBase` 读取 API_BASE，并提供统一的 `fetchJSON`（先 `res.text()` 再 `JSON.parse()`）、`showLoading`/`hideLoading`、`showToast` 辅助函数。

#### Scenario: API_BASE 配置化
- **WHEN** 页面加载
- **THEN** `API_BASE` 从 HTML 的 `data-api-base` 属性读取，不硬编码

#### Scenario: fetchJSON 错误处理
- **WHEN** API 返回非 JSON 或网络错误
- **THEN** `fetchJSON` 抛出包含原始文本的 Error，不覆盖错误信息

### Requirement: 视图切换
系统 SHALL 支持 9 个视图切换：dashboard、orders、steps、materials、products、product-dashboard、kanban、reports、settings，切换时自动加载对应数据。

#### Scenario: 切换视图
- **WHEN** 用户点击导航项
- **THEN** 切换到对应视图并自动加载该视图所需数据

### Requirement: 订单管理视图增强
系统 SHALL 在订单管理视图提供搜索（按订单号/客户名）、筛选（状态下拉 + 品类下拉）、分页控件，并适配 API 返回的分页响应格式 `{items, total, page, page_size, total_pages}`。

#### Scenario: 搜索订单
- **WHEN** 用户在搜索框输入关键词
- **THEN** 订单列表按订单号或客户名过滤显示

#### Scenario: 分页
- **WHEN** 用户点击下一页/页码
- **THEN** 加载对应页的订单数据并更新分页控件

### Requirement: 品类仪表盘视图
系统 SHALL 提供品类仪表盘视图，包含品类下拉框、统计卡片（总订单/制作中/已完成/完成率）、Mermaid 制作步骤流程图（节点按完成率着色）、ECharts 状态分布饼图、物料消耗汇总表格、最近订单表格。

#### Scenario: 加载品类仪表盘
- **WHEN** 用户切换到品类仪表盘视图并选择品类
- **THEN** 加载并渲染统计卡片、Mermaid 流程图、饼图、物料消耗表格、最近订单

#### Scenario: Mermaid 节点着色
- **WHEN** 渲染流程图
- **THEN** 完成节点为绿色、进行中为橙色、待开始为灰色，节点显示 "步骤名 X/Y" 进度

### Requirement: 看板视图
系统 SHALL 提供看板视图，5 列（待开始/制作中/已完成/已发货/已取消），每列显示订单卡片（订单号、客户、品类、数量、进度条），卡片按截止日期排序（逾期优先），每列顶部显示数量徽章。

#### Scenario: 看板展示
- **WHEN** 用户切换到看板视图
- **THEN** 5 列分别显示对应状态的订单卡片，每列顶部显示订单数量徽章

#### Scenario: 卡片点击
- **WHEN** 用户点击看板卡片
- **THEN** 打开订单详情弹窗

### Requirement: 通知系统
系统 SHALL 在页面加载时调用 `GET /api/notifications`，铃铛图标显示未读数量，点击展开下拉面板显示通知列表，每 60 秒自动轮询刷新。

#### Scenario: 通知显示
- **WHEN** 有未读通知
- **THEN** 铃铛图标显示未读数量徽章

#### Scenario: 通知轮询
- **WHEN** 页面保持打开
- **THEN** 每 60 秒自动刷新通知列表

### Requirement: 系统设置视图
系统 SHALL 提供系统设置视图，包含数据库状态检测、订单/物料 CSV 导出按钮、品类管理表格（创建/编辑/删除）。

#### Scenario: 导出 CSV
- **WHEN** 用户点击导出按钮
- **THEN** 触发对应 CSV 下载

#### Scenario: 品类管理
- **WHEN** 用户创建/编辑/删除品类
- **THEN** 品类表格更新并持久化到后端

### Requirement: CRUD 表单
系统 SHALL 提供品类创建/编辑表单（名称、描述、默认步骤）、物料创建表单（名称、单位、库存、预警阈值、单价）、物料库存调整功能。

#### Scenario: 创建品类
- **WHEN** 用户填写品类表单并提交
- **THEN** 调用 `POST /api/products` 创建品类并刷新列表

#### Scenario: 编辑品类
- **WHEN** 用户点击编辑并修改字段
- **THEN** 表单预填现有数据，提交后调用 `PUT /api/products/{id}` 更新

### Requirement: 成本分析可视化
系统 SHALL 在报表视图增加成本分析柱状图，调用 `GET /api/dashboard/cost-analysis`，使用 ECharts 展示各品类物料成本、售价、毛利。

#### Scenario: 成本分析渲染
- **WHEN** 用户切换到报表视图
- **THEN** 渲染成本分析柱状图，展示各品类成本/售价/毛利

### Requirement: 逾期订单高亮
系统 SHALL 在仪表盘增加逾期订单统计卡片（红色），并在订单列表中用红色背景高亮逾期订单行，调用 `GET /api/dashboard/overdue`。

#### Scenario: 逾期高亮
- **WHEN** 存在逾期订单
- **THEN** 仪表盘显示红色逾期卡片，订单列表中逾期行红色背景高亮

### Requirement: 批量订单状态更新
系统 SHALL 提供后端 `POST /api/orders/batch-status` 端点（接收 `{order_ids: [...], status: "shipped"}`），前端订单管理视图增加复选框 + 批量操作按钮。

#### Scenario: 批量更新
- **WHEN** 用户勾选多个订单并点击批量操作按钮
- **THEN** 调用批量端点更新状态并刷新列表

### Requirement: 后端事务回滚
系统 SHALL 在 `get_db()` 异常时执行 `rollback()`，避免残留脏数据。

#### Scenario: 异常回滚
- **WHEN** API 处理过程中抛出异常
- **THEN** 数据库会话执行 `rollback()` 后再 `close()`

### Requirement: 取消订单回退库存
系统 SHALL 在订单状态从 `in_progress` 转为 `cancelled` 时，遍历已分配物料回退库存（与 `delete()` 行为一致）。

#### Scenario: 取消回退
- **WHEN** 订单从制作中转为已取消
- **THEN** 已分配物料的库存回退，`is_allocated` 置为 False

### Requirement: Schema 字段完整
系统 SHALL 在 `MaterialOut` 包含 `unit_price`，在 `OrderOut` 包含 `due_date` 和 `selling_price`，订单详情响应包含 `product_id`。

#### Scenario: 字段返回
- **WHEN** 调用 `GET /api/materials`
- **THEN** 响应包含 `unit_price` 字段
- **WHEN** 调用 `GET /api/orders`
- **THEN** 响应包含 `due_date` 和 `selling_price` 字段
- **WHEN** 调用 `GET /api/orders/{id}`
- **THEN** 响应包含 `product_id` 字段

### Requirement: 后端 N+1 查询优化
系统 SHALL 在 `orders.py`、`export.py`、`notifications.py`、`dashboard.py` 中使用 `selectinload`/`joinedload` 预加载关联数据，消除 12 处 N+1 查询。

#### Scenario: 列表查询
- **WHEN** 查询订单列表/详情/导出/通知/逾期
- **THEN** 关联数据通过 JOIN/selectinload 一次性加载，无 N+1 查询

### Requirement: 输入验证增强
系统 SHALL 对 `StatusUpdate` 使用 `Literal["pending","in_progress","completed","shipped","cancelled"]`，对 `StockAdjust.delta` 增加 `gt=0` 或 `lt=0` 约束，对 `add_material` 校验 `quantity_per_unit > 0`。

#### Scenario: 非法状态
- **WHEN** 提交非法状态值
- **THEN** 返回 422 校验错误

### Requirement: 时间处理统一
系统 SHALL 统一使用 `datetime.now()`（本地时间）替换所有 `_now_naive()` 调用，保持数据存储和查询一致。

#### Scenario: 时间一致
- **WHEN** 创建/查询订单
- **THEN** 时间字段使用本地时间，无时区偏差

## MODIFIED Requirements

### Requirement: CLI 订单命令
CLI `order` 命令 SHALL 正确处理 Service 返回值：`create`/`import_order` 解构 `result["order"]`，`list_orders` 解构 `(orders, total)` 元组。

#### Scenario: CLI 列表
- **WHEN** 运行 `python -m crafter_erp.cli order list`
- **THEN** 正常显示订单列表，不报属性错误

#### Scenario: CLI 创建
- **WHEN** 运行 `python -m crafter_erp.cli order create`
- **THEN** 正常创建订单并显示订单信息

### Requirement: 产品分布查询
`product_dashboard.py` 与 `dashboard.py` 的产品分布查询 SHALL 使用正确的 JOIN 写法（`select(Product.name, func.count(Order.id)).join(Order.product).group_by(Product.name)`），不再使用无效的 `has().name`。

#### Scenario: 产品分布
- **WHEN** 调用 `GET /api/dashboard/product-distribution`
- **THEN** 返回按品类分组的订单数量，不崩溃

### Requirement: 产品更新
`ProductService` SHALL 提供 `update(product_id, data)` 方法，支持更新 `name`、`description`、`steps`。

#### Scenario: 更新品类
- **WHEN** 调用 `PUT /api/products/{id}`
- **THEN** 品类信息更新成功

### Requirement: 通知时间计算
`notifications.py` SHALL 使用 `today + timedelta(days=1)` + `<` 比较计算明日到期订单。

#### Scenario: 明日到期
- **WHEN** 查询明日到期订单
- **THEN** 正确返回明日到期的订单（不含今日）

### Requirement: 产品仪表盘 SQL 兼容
`product_dashboard.py` SHALL 使用 `CASE WHEN` 替代 `func.iif()`，保证 SQL 兼容性。

#### Scenario: SQL 兼容
- **WHEN** 调用产品仪表盘接口
- **THEN** SQL 在 SQLite 等数据库上正常执行

### Requirement: flush 调用精简
`order_service.py` SHALL 合并冗余 `flush()` 调用，从 3 次减为 1 次。

#### Scenario: flush 精简
- **WHEN** 创建/更新订单
- **THEN** 仅在必要位置调用一次 `flush()`

### Requirement: Router 异常处理统一
各 Router SHALL 统一 `ValueError` 异常处理，所有端点包含 try/except 返回 400 错误。

#### Scenario: 异常处理
- **WHEN** Service 抛出 `ValueError`
- **THEN** Router 捕获并返回 400 错误响应

### Requirement: charts.js 配置化
`charts.js` SHALL 从 `document.documentElement.dataset.apiBase` 读取 API_BASE，新增 `initProductDashboardChart()` 函数，错误处理与 app.js 统一，resize 时包含新增图表实例。

#### Scenario: 品类仪表盘图表
- **WHEN** 触发 `refresh-product-dashboard` 事件
- **THEN** 渲染品类仪表盘状态饼图

### Requirement: 品类仪表盘流程图增强
Mermaid 流程图 SHALL 节点颜色根据完成率动态着色（绿色=完成、橙色=进行中、灰色=待开始），节点显示 "步骤名 X/Y" 进度信息，品类切换时销毁旧 SVG 并重新渲染。

#### Scenario: 节点着色
- **WHEN** 渲染流程图
- **THEN** 节点按完成状态着色并显示进度信息

### Requirement: 看板视图增强
看板视图 SHALL 卡片按截止日期排序（逾期优先），卡片显示进度条，每列显示 WIP 数量徽章。

#### Scenario: 卡片排序
- **WHEN** 渲染看板
- **THEN** 卡片按截止日期排序，逾期订单优先显示
