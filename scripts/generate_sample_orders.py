"""生成示例订单 CSV 文件，用于批量导入演示。"""

import csv
import os
import random
from datetime import date, timedelta

# CSV 列名
FIELDNAMES = [
    "order_number",
    "product_name",
    "customer_name",
    "customer_contact",
    "quantity",
    "source",
    "due_date",
    "selling_price",
    "notes",
]

# 示例品类名称（与系统内置品类保持一致，若不存在则由导入接口按名称匹配或提示）
PRODUCT_NAMES = [
    "陶瓷杯",
    "皮革卡包",
    "手工陶瓷杯",
    "手工皮具钱包",
    "手工银饰项链",
    "手捏花瓶",
    "手工布艺包",
    "手工木勺",
]

# 订单来源平台
SOURCES = ["淘宝", "天猫", "闲鱼", "抖音", "小红书", "微信"]

# 示例备注
NOTES = [
    "请尽快发货",
    "客户要求定制刻字",
    "需要礼盒包装",
    "加急订单",
    "周末发货",
    "",
    "",
]


def generate_order_row(index: int) -> dict:
    """生成单条订单示例数据。"""
    # 部分订单号留空，测试系统自动生成
    order_number = f"TB-{date.today().strftime('%Y%m%d')}-{index:03d}" if random.random() > 0.2 else ""

    quantity = random.randint(1, 5)
    due_date = (date.today() + timedelta(days=random.randint(7, 30))).isoformat()
    selling_price = random.randint(50, 500)

    # 部分备注留空
    notes = random.choice(NOTES)

    return {
        "order_number": order_number,
        "product_name": random.choice(PRODUCT_NAMES),
        "customer_name": f"客户{index:03d}",
        "customer_contact": f"138{random.randint(10000000, 99999999)}",
        "quantity": quantity,
        "source": random.choice(SOURCES),
        "due_date": due_date,
        "selling_price": selling_price,
        "notes": notes,
    }


def main() -> None:
    """生成 20 条示例订单并写入 CSV。"""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    output_path = os.path.join(script_dir, "sample_orders.csv")

    random.seed(42)
    rows = [generate_order_row(i) for i in range(1, 21)]

    with open(output_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)

    print(f"已生成 {len(rows)} 条示例订单：{output_path}")


if __name__ == "__main__":
    main()
