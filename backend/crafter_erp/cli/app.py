"""手工艺者出单 ERP — CLI 主入口

使用方式:
    python -m crafter_erp.cli.app --help
    python -m crafter_erp.cli.app db init
    python -m crafter_erp.cli.app material add --name "陶土" --unit "kg" --stock 50
    python -m crafter_erp.cli.app product add --name "陶瓷杯" --steps "选料,拉坯,修坯,上釉,烧制,成品"
    python -m crafter_erp.cli.app order create --product 1 --customer "张三" --qty 2
    python -m crafter_erp.cli.app step advance 1
    python -m crafter_erp.cli.app step pending
"""

import typer
from rich.console import Console

from .db import app as db_app
from .material import app as material_app
from .product import app as product_app
from .order import app as order_app
from .step import app as step_app

app = typer.Typer(
    name="crafter-erp",
    help="🛠️ 手工艺者出单 ERP 系统 — CLI 调试工具",
    no_args_is_help=True,
)
console = Console()

# 注册子命令组
app.add_typer(db_app, name="db")
app.add_typer(material_app, name="material")
app.add_typer(product_app, name="product")
app.add_typer(order_app, name="order")
app.add_typer(step_app, name="step")


@app.command()
def version():
    """查看版本信息。"""
    from .. import __version__
    console.print(f"手工艺者出单 ERP v{__version__}")


@app.command()
def demo():
    """一键生成演示数据（初始化数据库 + 示例品类/物料/订单）。

    方便快速体验完整流程。
    """
    from ..database import init_db, engine, Base
    from ..models import Material  # noqa: F401
    from ..schemas import MaterialCreate, ProductCreate, OrderCreate
    from ..services import MaterialService, ProductService, OrderService, StepService
    from ..database import get_session

    # 重置数据库
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    console.print("[bold green]✓[/] 数据库已初始化")

    with get_session() as session:
        # ── 物料 ──
        mat_svc = MaterialService(session)
        clay = mat_svc.create(MaterialCreate(name="陶土", unit="kg", stock=100, low_stock_threshold=20))
        glaze = mat_svc.create(MaterialCreate(name="透明釉", unit="kg", stock=10, low_stock_threshold=5))
        leather = mat_svc.create(MaterialCreate(name="植鞣革", unit="平方分米", stock=50, low_stock_threshold=10))
        thread = mat_svc.create(MaterialCreate(name="蜡线", unit="米", stock=200, low_stock_threshold=30))
        console.print("[bold green]✓[/] 已创建 4 种物料")

        # ── 品类 ──
        prod_svc = ProductService(session)
        cup = prod_svc.create(ProductCreate(
            name="陶瓷杯",
            description="手工拉坯陶瓷杯",
            default_steps=["选料", "拉坯", "修坯", "上釉", "烧制", "成品检验"],
        ))
        wallet = prod_svc.create(ProductCreate(
            name="皮革卡包",
            description="手工植鞣革卡包",
            default_steps=["选料", "裁切", "打孔", "缝制", "封边", "成品检验"],
        ))
        console.print("[bold green]✓[/] 已创建 2 个品类（陶瓷杯、皮革卡包）")

        # 关联物料
        prod_svc.add_material(cup.id, clay.id, 0.5)       # 每杯 0.5kg 陶土
        prod_svc.add_material(cup.id, glaze.id, 0.05)     # 每杯 0.05kg 釉
        prod_svc.add_material(wallet.id, leather.id, 2.0)  # 每卡包 2 平方分米皮革
        prod_svc.add_material(wallet.id, thread.id, 1.5)   # 每卡包 1.5米蜡线
        console.print("[bold green]✓[/] 物料模板已关联")

        # ── 订单 ──
        order_svc = OrderService(session)
        o1 = order_svc.create(OrderCreate(
            order_number="TB-20260619-001",
            product_id=cup.id,
            customer_name="张三",
            customer_contact="13800138000",
            quantity=5,
            source="淘宝",
            notes="要天蓝色，杯身刻字「岁月静好」",
        ))
        o2 = order_svc.create(OrderCreate(
            order_number="XY-20260619-002",
            product_id=wallet.id,
            customer_name="李四",
            quantity=3,
            source="闲鱼",
        ))
        console.print("[bold green]✓[/] 已创建 2 个示例订单")

        # 推进第一个订单的步骤
        step_svc = StepService(session)
        step_svc.advance(o1.id)  # 开始选料
        step_svc.advance(o1.id)  # 完成选料 → 开始拉坯

    console.print("\n[bold cyan]🎉 演示数据已就绪！[/]")
    console.print("\n[bold]试试这些命令:[/]")
    console.print("  [dim]python -m crafter_erp.cli.app order list[/]")
    console.print("  [dim]python -m crafter_erp.cli.app order show 1[/]")
    console.print("  [dim]python -m crafter_erp.cli.app step pending[/]")
    console.print("  [dim]python -m crafter_erp.cli.app step advance 1[/]")


if __name__ == "__main__":
    app()
