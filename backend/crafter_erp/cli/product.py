"""手工艺品品类管理命令"""

import typer
from rich.console import Console
from rich.table import Table

from ..database import get_session
from ..schemas import ProductCreate
from ..services import ProductService

app = typer.Typer(help="品类管理：创建品类、设定步骤、关联物料")
console = Console()


@app.command("add")
def add(
    name: str = typer.Option(..., "--name", "-n", help="品类名称, 如: 陶瓷杯"),
    description: str = typer.Option("", "--desc", "-d", help="品类描述"),
    steps: str = typer.Option(
        "", "--steps", "-s",
        help='默认步骤, 逗号分隔, 如: "选料,设计,切割开料,打磨,成品"',
    ),
):
    """添加新品类（可同时设定默认步骤）。"""
    step_list = [s.strip() for s in steps.split(",") if s.strip()] if steps else []
    with get_session() as session:
        svc = ProductService(session)
        product = svc.create(
            ProductCreate(name=name, description=description or None, default_steps=step_list)
        )
        console.print(f"[bold green]✓[/] 已添加品类: {product.name} (ID={product.id})")
        if step_list:
            console.print(f"  默认步骤: {' → '.join(step_list)}")


@app.command("list")
def list_all():
    """列出所有品类。"""
    with get_session() as session:
        svc = ProductService(session)
        products = svc.list_all()

        if not products:
            console.print("[yellow]暂无品类记录[/]")
            return

        table = Table(title="手工艺品品类列表")
        table.add_column("ID", style="dim", width=4)
        table.add_column("名称", style="cyan")
        table.add_column("默认步骤")
        table.add_column("描述")

        for p in products:
            steps = svc.get_default_steps(p)
            steps_str = " → ".join(steps) if steps else "[dim]未设定[/]"
            table.add_row(str(p.id), p.name, steps_str, p.description or "")

        console.print(table)


@app.command("set-steps")
def set_steps(
    product_id: int = typer.Argument(..., help="品类ID"),
    steps: str = typer.Argument(
        ..., help='步骤列表, 逗号分隔, 如: "选料,设计,切割开料,成品"'
    ),
):
    """设定/更新品类的默认步骤。"""
    step_list = [s.strip() for s in steps.split(",") if s.strip()]
    with get_session() as session:
        svc = ProductService(session)
        product = svc.set_default_steps(product_id, step_list)
        if not product:
            console.print(f"[red]✗ 品类不存在: ID={product_id}[/]")
            raise typer.Exit(1)
        console.print(f"[bold green]✓[/] {product.name} 默认步骤已更新:")
        console.print(f"  {' → '.join(step_list)}")


@app.command("add-material")
def add_material(
    product_id: int = typer.Argument(..., help="品类ID"),
    material_id: int = typer.Argument(..., help="物料ID"),
    quantity: float = typer.Argument(..., help="单件用量"),
):
    """关联物料到品类（设定单件用量）。"""
    with get_session() as session:
        svc = ProductService(session)
        link = svc.add_material(product_id, material_id, quantity)
        if not link:
            console.print(f"[red]✗ 品类或物料不存在[/]")
            raise typer.Exit(1)
        console.print(
            f"[bold green]✓[/] 已关联: 品类ID={product_id} → 物料ID={material_id}, "
            f"单件用量={quantity}"
        )


@app.command("show")
def show(product_id: int = typer.Argument(..., help="品类ID")):
    """查看品类详情（含步骤 + 物料模板）。"""
    with get_session() as session:
        svc = ProductService(session)
        product = svc.get(product_id)
        if not product:
            console.print(f"[red]✗ 品类不存在: ID={product_id}[/]")
            raise typer.Exit(1)

        steps = svc.get_default_steps(product)
        materials = svc.get_materials(product.id)

        console.print(f"\n[bold cyan]品类: {product.name}[/] (ID={product.id})")
        console.print(f"  描述: {product.description or '无'}")

        console.print(f"\n[bold]默认步骤:[/]")
        if steps:
            for i, s in enumerate(steps, 1):
                console.print(f"  {i}. {s}")
        else:
            console.print("  [dim]未设定[/]")

        console.print(f"\n[bold]物料模板:[/]")
        if materials:
            table = Table(show_header=True, header_style="bold")
            table.add_column("物料ID", width=8)
            table.add_column("物料名称")
            table.add_column("单件用量", justify="right")
            table.add_column("单位")
            for pm in materials:
                table.add_row(
                    str(pm.material_id),
                    pm.material.name,
                    f"{pm.quantity_per_unit}",
                    pm.material.unit,
                )
            console.print(table)
        else:
            console.print("  [dim]未关联物料[/]")
