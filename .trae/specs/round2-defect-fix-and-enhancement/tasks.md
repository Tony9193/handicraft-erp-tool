# Tasks

## 第一阶段：致命缺陷修复（后端）

- [x] Task 1: 修复 `product_dashboard.py` 的 `has().name` 崩溃
  - [x] SubTask 1.1: 将 `select(Order.product.has().name, func.count(Order.id))` 改为 `select(Product.name, func.count(Order.id)).join(Order.product).group_by(Product.name)`
  - [x] SubTask 1.2: 导入 `Product` 模型
  - [x] SubTask 1.3: 顺带将 `func.iif()` 改为 `CASE WHEN` 兼容写法
- [x] Task 2: 修复 `dashboard.py` 的 `has().name` 崩溃
  - [x] SubTask 2.1: 在 `get_product_distribution()` 中改为 JOIN 写法
  - [x] SubTask 2.2: 导入 `Product` 模型
- [x] Task 3: 在 `ProductService` 新增 `update()` 方法
  - [x] SubTask 3.1: 实现 `update(product_id, data)` 支持 `name`/`description`/`steps` 更新
  - [x] SubTask 3.2: 复用 `set_default_steps` 处理步骤更新
- [x] Task 4: 修复 `cli/order.py` 返回值类型不匹配
  - [x] SubTask 4.1: `create` 命令解构 `result["order"]`
  - [x] SubTask 4.2: `import_order` 命令解构 `result["order"]`
  - [x] SubTask 4.3: `list_orders` 命令解构 `(orders, total)` 元组
- [x] Task 5: `deps.py` 增加事务回滚
  - [x] SubTask 5.1: 在 `get_db()` 的 `yield` 后增加 `except` 块执行 `rollback()`

## 第二阶段：高风险缺陷修复（后端）

- [x] Task 6: 取消订单时回退物料库存
  - [x] SubTask 6.1: 在 `order_service.update_status()` 中，目标状态为 `cancelled` 时遍历已分配物料回退库存
  - [x] SubTask 6.2: 将 `is_allocated` 置为 False
- [x] Task 7: Schema 字段补全
  - [x] SubTask 7.1: `MaterialOut` 增加 `unit_price: Optional[float]`
  - [x] SubTask 7.2: `OrderOut` 增加 `due_date: Optional[datetime]` 和 `selling_price: Optional[float]`
- [x] Task 8: 订单详情响应补全 `product_id`
  - [x] SubTask 8.1: 在 `orders.py` 的 `get_order()` 详情响应中增加 `"product_id": order.product_id`

## 第三阶段：中低风险优化（后端）

- [x] Task 9: N+1 查询批量修复
  - [x] SubTask 9.1: `orders.py` `list_orders()` 用 JOIN 子查询批量获取当前步骤
  - [x] SubTask 9.2: `orders.py` `get_order()` 在 `OrderService.get_detail()` 中加 `joinedload(Order.product)` + `joinedload(Order.materials).joinedload(OrderMaterial.material)`
  - [x] SubTask 9.3: `export.py` 查询时加 `joinedload(Order.product)`
  - [x] SubTask 9.4: `notifications.py` 查询逾期订单时加 `joinedload(Order.product)`
  - [x] SubTask 9.5: `dashboard.py` `get_overdue()` 加 `joinedload(Order.product)`
- [x] Task 10: 输入验证增强
  - [x] SubTask 10.1: `orders.py` `StatusUpdate` 改为 `Literal["pending","in_progress","completed","shipped","cancelled"]`
  - [x] SubTask 10.2: `materials.py` `StockAdjust` 增加 `delta` 约束（`gt=0` 或 `lt=0`）
  - [x] SubTask 10.3: `products.py` `add_material()` 增加 `quantity_per_unit > 0` 校验
- [x] Task 11: 时间处理统一为本地时间
  - [x] SubTask 11.1: `models.py` 将 `_now_naive()` 改为 `datetime.now()`
  - [x] SubTask 11.2: 替换所有 `_now_naive()` 调用
- [x] Task 12: 其他低风险修复
  - [x] SubTask 12.1: `notifications.py` 的 `tomorrow` 计算改为 `today + timedelta(days=1)` + `<` 比较
  - [x] SubTask 12.2: `order_service.py` 合并冗余 `flush()` 调用（3 次减为 1 次）
  - [x] SubTask 12.3: 各 Router 统一 `ValueError` 异常处理（缺少 try/except 的端点补全）

## 第四阶段：前端 JS 全面重写

- [x] Task 13: `app.js` 基础设施层重写
  - [x] SubTask 13.1: API_BASE 从 `document.documentElement.dataset.apiBase` 读取
  - [x] SubTask 13.2: `fetchJSON` 重构（先 `res.text()` 再 `JSON.parse()`）
  - [x] SubTask 13.3: 新增 `showLoading`/`hideLoading` 全局加载状态辅助函数
  - [x] SubTask 13.4: 保留现有 `showToast`
- [x] Task 14: 视图切换增强
  - [x] SubTask 14.1: 支持 9 个视图（dashboard/orders/steps/materials/products/product-dashboard/kanban/reports/settings）
  - [x] SubTask 14.2: 切换时自动加载对应数据
- [x] Task 15: 仪表盘视图（保持 + 增强）
  - [x] SubTask 15.1: 统计卡片、待处理步骤、物料库存条、最近订单表格
  - [x] SubTask 15.2: 适配分页 API 响应格式 `{items, total, page, page_size, total_pages}`
  - [x] SubTask 15.3: 增加逾期订单统计卡片（红色）
- [x] Task 16: 订单管理视图（新增搜索/筛选/分页）
  - [x] SubTask 16.1: 搜索框（按订单号/客户名）
  - [x] SubTask 16.2: 筛选（状态下拉 + 品类下拉）
  - [x] SubTask 16.3: 分页控件（上一页/下一页/页码）
  - [x] SubTask 16.4: 适配 API 分页响应
  - [x] SubTask 16.5: 逾期订单行红色背景高亮
- [x] Task 17: 品类仪表盘视图（全新）
  - [x] SubTask 17.1: 品类下拉框加载产品列表
  - [x] SubTask 17.2: 统计卡片（总订单/制作中/已完成/完成率）
  - [x] SubTask 17.3: Mermaid 流程图（`mermaid.render()` 动态渲染，节点按完成率着色，显示 "步骤名 X/Y" 进度）
  - [x] SubTask 17.4: ECharts 饼图（订单状态分布）
  - [x] SubTask 17.5: 物料消耗汇总表格
  - [x] SubTask 17.6: 最近订单表格
  - [x] SubTask 17.7: 品类切换时销毁旧 SVG 并重新渲染
- [x] Task 18: 看板视图（全新）
  - [x] SubTask 18.1: 5 列（待开始/制作中/已完成/已发货/已取消）
  - [x] SubTask 18.2: 每列显示订单卡片（订单号、客户、品类、数量、进度条）
  - [x] SubTask 18.3: 卡片点击打开订单详情弹窗
  - [x] SubTask 18.4: 每列顶部显示订单数量徽章
  - [x] SubTask 18.5: 卡片按截止日期排序（逾期优先）
- [x] Task 19: 通知系统（全新）
  - [x] SubTask 19.1: 页面加载时调用 `GET /api/notifications`
  - [x] SubTask 19.2: 铃铛图标显示未读数量
  - [x] SubTask 19.3: 点击展开下拉面板显示通知列表
  - [x] SubTask 19.4: 每 60 秒自动轮询刷新
- [x] Task 20: 系统设置视图（全新）
  - [x] SubTask 20.1: 数据库状态检测
  - [x] SubTask 20.2: 导出按钮（订单 CSV、物料 CSV）
  - [x] SubTask 20.3: 品类管理表格（创建/编辑/删除）
- [x] Task 21: CRUD 表单（全新）
  - [x] SubTask 21.1: 品类创建表单（名称、描述、默认步骤）
  - [x] SubTask 21.2: 品类编辑表单（预填现有数据）
  - [x] SubTask 21.3: 物料创建表单（名称、单位、库存、预警阈值、单价）
  - [x] SubTask 21.4: 物料库存调整（保持现有功能）
- [x] Task 22: 订单操作（保持 + 增强）
  - [x] SubTask 22.1: 订单详情弹窗
  - [x] SubTask 22.2: 状态推进（ship/cancel）集成状态机约束
  - [x] SubTask 22.3: 删除订单（确认后调用 DELETE API）
  - [x] SubTask 22.4: 创建/导入订单（保持现有功能）
- [x] Task 23: `charts.js` 更新
  - [x] SubTask 23.1: API_BASE 从 `document.documentElement.dataset.apiBase` 读取
  - [x] SubTask 23.2: 新增 `initProductDashboardChart()` 函数
  - [x] SubTask 23.3: 新增 `refresh-product-dashboard` 事件监听
  - [x] SubTask 23.4: fetchJSON 错误处理与 app.js 统一
  - [x] SubTask 23.5: 响应 `resize` 时包含新增图表实例

## 第五阶段：新功能增强

- [x] Task 24: 成本分析可视化
  - [x] SubTask 24.1: `app.js` 在报表视图增加成本分析柱状图（调用 `GET /api/dashboard/cost-analysis`）
  - [x] SubTask 24.2: `charts.js` 新增成本分析图表渲染函数
  - [x] SubTask 24.3: `crafter-erp-ui.html` 增加成本分析图表容器
- [x] Task 25: 逾期订单高亮
  - [x] SubTask 25.1: 仪表盘统计卡片增加"逾期订单"卡片（红色）
  - [x] SubTask 25.2: 订单列表中逾期订单行红色背景高亮
  - [x] SubTask 25.3: 调用 `GET /api/dashboard/overdue`
- [x] Task 26: 批量操作（订单状态批量更新）
  - [x] SubTask 26.1: 后端 `orders.py` 新增 `POST /api/orders/batch-status` 端点（接收 `{order_ids, status}`）
  - [x] SubTask 26.2: 前端订单管理视图增加复选框
  - [x] SubTask 26.3: 前端增加批量操作按钮
- [x] Task 27: 品类仪表盘流程图增强
  - [x] SubTask 27.1: Mermaid 节点颜色根据完成率动态着色（绿色=完成、橙色=进行中、灰色=待开始）
  - [x] SubTask 27.2: 节点显示 "步骤名 X/Y" 进度信息
  - [x] SubTask 27.3: 品类切换时销毁旧 SVG 并重新渲染
- [x] Task 28: 看板视图增强
  - [x] SubTask 28.1: 卡片按截止日期排序（逾期优先）
  - [x] SubTask 28.2: 卡片显示进度条
  - [x] SubTask 28.3: 每列显示 WIP 数量徽章

## Task Dependencies

- Task 3（ProductService.update）独立，可与 Task 1/2/4/5 并行
- Task 6/7/8 依赖后端基础稳定，可与 Task 9/10/11/12 并行
- Task 13（app.js 基础设施）是 Task 14-22 的前置依赖
- Task 23（charts.js）独立于 app.js，可并行
- Task 24/25/26/27/28 依赖 Task 13-23 完成
- Task 26.1（后端批量端点）独立，可与前端任务并行
