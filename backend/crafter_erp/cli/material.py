"""物料库存管理命令"""

import typer
from rich.console import Console
from rich.table import Table

from ..database import get_session
from ..schemas import MaterialCreate, MaterialUpdate
from ..services import MaterialService

app = typer.Typer(help="物料库存管理：添加、查看、调整库存、低库存预警")
console = Console()


@app.command("add")
def add(
    name: str = typer.Option(..., "--name", "-n", help="物料名称"),
    unit: str = typer.Option("个", "--unit", "-u", help="计量单位"),
    stock: float = typer.Option(0, "--stock", "-s", help="初始库存"),
    low: float = typer.Option(0, "--low", "-l", help="低库存预警阈值"),
    remark: str = typer.Option("", "--remark", "-r", help="备注"),
):
    """添加新物料。"""
    with get_session() as session:
        svc = MaterialService(session)
        material = svc.create(
            MaterialCreate(
                name=name, unit=unit, stock=stock,
                low_stock_threshold=low, remark=remark or None,
            )
        )
        console.print(
            f"[bold green]✓[/] 已添加物料: {material.name} "
            f"(ID={material.id}, 库存={material.stock}{material.unit})"
        )


@app.command("list")
def list_all():
    """列出所有物料。"""
    with get_session() as session:
        svc = MaterialService(session)
        materials = svc.list_all()

        if not materials:
            console.print("[yellow]暂无物料记录[/]")
            return

        table = Table(title="物料库存列表")
        table.add_column("ID", style="dim", width=4)
        table.add_column("名称", style="cyan")
        table.add_column("库存", justify="right")
        table.add_column("单位")
        table.add_column("预警阈值", justify="right")
        table.add_column("状态")
        table.add_column("备注")

        for m in materials:
            status = "[red]低库存[/]" if m.stock <= m.low_stock_threshold else "[green]正常[/]"
            table.add_row(
                str(m.id), m.name, f"{m.stock}", m.unit,
                f"{m.low_stock_threshold}", status, m.remark or "",
            )

        console.print(table)


@app.command("stock")
def adjust_stock(
    material_id: int = typer.Argument(..., help="物料ID"),
    delta: float = typer.Option(
        ..., "--delta", "-d", help="增减量（正数入库，负数出库）"
    ),
):
    """调整物料库存（入库/出库）。

    出库示例（库存减少 6）:
        python -m crafter_erp.cli.app material stock 2 --delta -6
    """
    with get_session() as session:
        svc = MaterialService(session)
        material = svc.adjust_stock(material_id, delta)
        if not material:
            console.print(f"[red]✗ 物料不存在: ID={material_id}[/]")
            raise typer.Exit(1)
        console.print(
            f"[bold green]✓[/] {material.name} 库存调整: "
            f"{material.stock - delta:+.1f} → [bold]{material.stock}[/]{material.unit}"
        )


@app.command("low-stock")
def low_stock():
    """查看低库存物料（库存 ≤ 预警阈值）。"""
    with get_session() as session:
        svc = MaterialService(session)
        materials = svc.list_low_stock()

        if not materials:
            console.print("[green]✓ 所有物料库存充足[/]")
            return

        table = Table(title="[red]低库存预警[/]")
        table.add_column("ID", style="dim", width=4)
        table.add_column("名称", style="cyan")
        table.add_column("当前库存", justify="right")
        table.add_column("预警阈值", justify="right")
        table.add_column("单位")

        for m in materials:
            table.add_row(
                str(m.id), m.name,
                f"[red]{m.stock}[/]", f"{m.low_stock_threshold}", m.unit,
            )
        console.print(table)
