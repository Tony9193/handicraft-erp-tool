# Checklist

## 第一阶段：致命缺陷修复（后端）

- [x] `product_dashboard.py` 不再使用 `has().name`，改为 JOIN 写法
- [x] `product_dashboard.py` 的 `func.iif()` 改为 `CASE WHEN`
- [x] `dashboard.py` 的 `get_product_distribution()` 不再使用 `has().name`
- [x] `ProductService.update()` 方法已实现，支持 `name`/`description`/`steps` 更新
- [x] `cli/order.py` 的 `create` 命令正确解构 `result["order"]`
- [x] `cli/order.py` 的 `import_order` 命令正确解构 `result["order"]`
- [x] `cli/order.py` 的 `list_orders` 命令正确解构 `(orders, total)` 元组
- [x] `deps.py` 的 `get_db()` 在异常时执行 `rollback()`

## 第二阶段：高风险缺陷修复（后端）

- [x] `order_service.update_status()` 在转为 `cancelled` 时回退已分配物料库存
- [x] `MaterialOut` 包含 `unit_price` 字段
- [x] `OrderOut` 包含 `due_date` 和 `selling_price` 字段
- [x] `orders.py` 的 `get_order()` 详情响应包含 `product_id`

## 第三阶段：中低风险优化（后端）

- [x] `orders.py` `list_orders()` 无 N+1 查询（JOIN 子查询批量获取当前步骤）
- [x] `orders.py` `get_order()` 无 N+1 查询（joinedload product + materials.material）
- [x] `export.py` 无 N+1 查询（joinedload product）
- [x] `notifications.py` 无 N+1 查询（joinedload product）
- [x] `dashboard.py` `get_overdue()` 无 N+1 查询（joinedload product）
- [x] `StatusUpdate` 使用 `Literal` 类型约束
- [x] `StockAdjust.delta` 增加 `gt=0` 或 `lt=0` 约束
- [x] `products.py` `add_material()` 校验 `quantity_per_unit > 0`
- [x] `models.py` 的 `_now_naive()` 改为 `datetime.now()`
- [x] 所有 `_now_naive()` 调用已替换（含 notifications.py）
- [x] `notifications.py` 的 `tomorrow` 计算改为 `today + timedelta(days=1)` + `<` 比较
- [x] `order_service.py` 冗余 `flush()` 调用合并为 1 次
- [x] 各 Router 统一 `ValueError` 异常处理
- [x] `order_service.list_all()` 预加载 product（消除列表 N+1）

## 第四阶段：前端 JS 全面重写

- [x] `app.js` 的 API_BASE 从 `data-api-base` 读取，不硬编码
- [x] `app.js` 的 `fetchJSON` 先 `res.text()` 再 `JSON.parse()`
- [x] `app.js` 提供 `showLoading`/`hideLoading` 全局辅助函数
- [x] `app.js` 支持 9 个视图切换并自动加载数据
- [x] 仪表盘视图适配分页 API 响应格式
- [x] 仪表盘视图包含逾期订单统计卡片（红色）
- [x] 订单管理视图包含搜索框（订单号/客户名）
- [x] 订单管理视图包含筛选（状态下拉 + 品类下拉）
- [x] 订单管理视图包含分页控件
- [x] 订单管理视图逾期订单行红色背景高亮
- [x] 品类仪表盘视图包含品类下拉框
- [x] 品类仪表盘视图包含统计卡片（总订单/制作中/已完成/完成率）
- [x] 品类仪表盘视图 Mermaid 流程图动态渲染
- [x] 品类仪表盘视图包含 ECharts 状态分布饼图
- [x] 品类仪表盘视图包含物料消耗汇总表格
- [x] 品类仪表盘视图包含最近订单表格
- [x] 品类切换时销毁旧 SVG 并重新渲染
- [x] 看板视图包含 5 列（待开始/制作中/已完成/已发货/已取消）
- [x] 看板卡片显示订单号、客户、品类、数量、进度条
- [x] 看板卡片点击打开订单详情弹窗
- [x] 看板每列顶部显示订单数量徽章
- [x] 通知系统页面加载时调用 `GET /api/notifications`
- [x] 通知铃铛显示未读数量
- [x] 通知点击展开下拉面板
- [x] 通知每 60 秒自动轮询
- [x] 系统设置视图包含数据库状态检测
- [x] 系统设置视图包含订单/物料 CSV 导出按钮
- [x] 系统设置视图包含品类管理表格（创建/编辑/删除）
- [x] 品类创建表单（名称、描述、默认步骤）
- [x] 品类编辑表单预填现有数据
- [x] 物料创建表单（名称、单位、库存、预警阈值、单价）
- [x] 物料库存调整功能正常
- [x] 订单详情弹窗正常
- [x] 状态推进（ship/cancel）集成状态机约束
- [x] 删除订单（确认后调用 DELETE API）
- [x] 创建/导入订单功能正常
- [x] `charts.js` 的 API_BASE 从 `data-api-base` 读取
- [x] `charts.js` 包含 `initProductDashboardChart()` 函数
- [x] `charts.js` 监听 `refresh-product-dashboard` 事件
- [x] `charts.js` 的 fetchJSON 错误处理与 app.js 统一
- [x] `charts.js` resize 时包含新增图表实例

## 第五阶段：新功能增强

- [x] 报表视图包含成本分析柱状图
- [x] 成本分析调用 `GET /api/dashboard/cost-analysis`
- [x] 成本分析展示各品类物料成本、售价、毛利
- [x] 仪表盘包含逾期订单卡片（红色）
- [x] 订单列表逾期订单行红色背景高亮
- [x] 调用 `GET /api/dashboard/overdue`
- [x] 后端 `POST /api/orders/batch-status` 端点已实现
- [x] 前端订单管理视图包含复选框
- [x] 前端订单管理视图包含批量操作按钮
- [x] Mermaid 节点按完成率动态着色（绿色=完成、橙色=进行中、灰色=待开始）
- [x] Mermaid 节点显示 "步骤名 X/Y" 进度信息
- [x] 品类切换时销毁旧 SVG 并重新渲染
- [x] 看板卡片按截止日期排序（逾期优先）
- [x] 看板卡片显示进度条
- [x] 看板每列显示 WIP 数量徽章

## 验证步骤

- [x] 调用 `GET /api/dashboard/product-distribution` 不再崩溃
- [x] 调用 `PUT /api/products/1` 品类编辑正常
- [x] 运行 `python -m crafter_erp.cli order list` 不报错
- [x] 模拟 API 异常后后续请求不受脏数据影响
- [x] 创建订单 → 开始制作 → 取消 → 物料库存恢复
- [x] 调用 `GET /api/materials` 返回 `unit_price`
- [x] 调用 `GET /api/orders` 返回 `due_date`/`selling_price`
- [x] 调用 `GET /api/orders/{id}` 返回 `product_id`
- [x] 打开每个视图数据正确加载
- [x] 搜索/筛选/分页功能正常
- [x] 品类仪表盘 Mermaid 流程图渲染正确
- [x] 看板视图 5 列显示正确
- [x] 通知铃铛显示正确
- [x] 报表视图成本分析图表正确渲染
- [x] 逾期订单卡片和列表高亮显示
- [x] 勾选多个订单 → 批量标记为已发货 → 状态更新
