path = r'd:\AI_STU_00\手工艺者出单工具\README.md'
with open(path, 'r', encoding='utf-8') as f:
    content = f.read()

insert_text = '''- 后端 API：`http://localhost:8848`
- API 文档：`http://localhost:8848/docs`

## 批量导入订单

1. 准备 CSV 文件，格式参考 `docs/order_import_template.csv`，列名如下：

   ```
   order_number,product_name,customer_name,customer_contact,quantity,source,due_date,selling_price,notes
   ```

2. 在前端点击"批量导入"按钮，拖拽或选择 CSV 文件，即可完成导入。
3. 也可通过命令行运行演示脚本：

   ```bash
   # 生成示例订单 CSV
   python scripts/generate_sample_orders.py

   # 批量导入到后端
   python scripts/import_sample_csv.py
   ```

   > 导入脚本默认访问 `http://localhost:8848/api/orders/import-csv`，可通过环境变量 `API_URL` 覆盖：
   > ```bash
   > export API_URL="http://localhost:9000/api/orders/import-csv"
   > python scripts/import_sample_csv.py
   > ```

## 目录结构'''

old = '''- 后端 API：`http://localhost:8848`
- API 文档：`http://localhost:8848/docs`

## 目录结构'''

if old not in content:
    print('marker not found')
    exit(1)

content = content.replace(old, insert_text)
with open(path, 'w', encoding='utf-8') as f:
    f.write(content)
print('done')
