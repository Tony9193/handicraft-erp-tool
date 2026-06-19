# Checklist

- [x] `order_service.py` 包含 `import_csv()` 方法
- [x] CSV 列名大小写不敏感
- [x] `product_name` 可自动匹配 `product_id`
- [x] 空 `order_number` 自动生成
- [x] 重复 `order_number` 跳过并记录
- [x] 日期和售价解析正确
- [x] `POST /api/orders/import-csv` 端点可用
- [x] API 支持 multipart/form-data 上传
- [x] API 返回统一导入结果格式
- [x] 前端批量导入按钮打开 CSV 模态框
- [x] 模态框支持拖拽上传
- [x] 拖拽区域有视觉高亮反馈
- [x] 显示 CSV 格式说明
- [x] 显示导入结果摘要
- [x] 导入成功后刷新订单列表
- [x] `scripts/generate_sample_orders.py` 可生成示例 CSV
- [x] `scripts/import_sample_csv.py` 可批量导入示例 CSV
- [x] `docs/order_import_template.csv` 存在
- [x] `README.md` 包含批量导入说明

## 验证步骤

- [x] 调用 `POST /api/orders/import-csv` 上传 CSV 返回成功
- [x] 上传含重复订单号的 CSV，重复项被跳过
- [x] 上传含不存在的 `product_name` 的 CSV，返回失败明细
- [x] 前端拖拽 CSV 文件后成功上传（代码实现并绑定事件）
- [x] 运行 `python scripts/generate_sample_orders.py` 生成 CSV
- [x] 运行 `python scripts/import_sample_csv.py` 成功导入
