"""订单管理命令"""

import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from ..database import get_session
from ..schemas import OrderCreate
from ..services import OrderService

app = typer.Typer(help="订单管理：创建、导入、查看、状态更新")
console = Console()


@app.command("create")
def create(
    product_id: int = typer.Option(..., "--product", "-p", help="品类ID"),
    order_number: str = typer.Option("", "--number", "-o", help="订单号（留空则自动生成）"),
    customer: str = typer.Option(..., "--customer", "-c", help="客户姓名"),
    contact: str = typer.Option("", "--contact", help="客户联系方式"),
    quantity: int = typer.Option(1, "--qty", "-q", help="订购数量"),
    source: str = typer.Option("手动录入", "--source", help="订单来源"),
    notes: str = typer.Option("", "--notes", help="订单备注"),
):
    """创建订单（自动生成步骤 + 匹配物料）。"""
    import uuid

    if not order_number:
        order_number = f"MAN-{uuid.uuid4().hex[:8].upper()}"

    with get_session() as session:
        svc = OrderService(session)
        try:
            result = svc.create(
                OrderCreate(
                    order_number=order_number,
                    product_id=product_id,
                    customer_name=customer,
                    customer_contact=contact or None,
                    quantity=quantity,
                    source=source,
                    notes=notes or None,
                )
            )
        except ValueError as e:
            console.print(f"[red]✗ {e}[/]")
            raise typer.Exit(1)

        order = result["order"]
        warnings = result["warnings"]

        console.print(f"[bold green]✓[/] 订单创建成功!")
        console.print(f"  订单号: {order.order_number}")
        console.print(f"  品类: {order.product.name}")
        console.print(f"  客户: {order.customer_name} (x{order.quantity})")
        console.print(f"  来源: {order.source}")

        detail = svc.get_detail(order.id)
        if detail:
            if detail["steps"]:
                console.print(f"  步骤: {' → '.join(s.name for s in detail['steps'])}")
            if detail["materials"]:
                console.print(f"  物料: {len(detail['materials'])} 项已自动匹配")

        if warnings:
            console.print(f"[yellow]⚠ 库存预警 ({len(warnings)}):[/]")
            for w in warnings:
                console.print(f"  - {w}")


@app.command("import")
def import_order(
    product_id: int = typer.Option(..., "--product", "-p", help="品类ID"),
    order_number: str = typer.Option(..., "--number", "-o", help="电商平台订单号"),
    customer: str = typer.Option(..., "--customer", "-c", help="客户姓名"),
    contact: str = typer.Option("", "--contact", help="客户联系方式"),
    quantity: int = typer.Option(1, "--qty", "-q", help="订购数量"),
    platform: str = typer.Option("淘宝", "--platform", help="电商平台: 淘宝/天猫/闲鱼/抖音/小红书/微信"),
    notes: str = typer.Option("", "--notes", help="订单备注"),
):
    """从电商平台导入订单。"""
    with get_session() as session:
        svc = OrderService(session)
        try:
            result = svc.create(
                OrderCreate(
                    order_number=order_number,
                    product_id=product_id,
                    customer_name=customer,
                    customer_contact=contact or None,
                    quantity=quantity,
                    source=platform,
                    notes=notes or None,
                )
            )
        except ValueError as e:
            console.print(f"[red]✗ {e}[/]")
            raise typer.Exit(1)

        order = result["order"]
        warnings = result["warnings"]

        console.print(f"[bold green]✓[/] 订单导入成功! (来源: {platform})")
        console.print(f"  订单号: {order.order_number}")
        console.print(f"  品类: {order.product.name} | 客户: {order.customer_name} | 数量: {order.quantity}")

        if warnings:
            console.print(f"[yellow]⚠ 库存预警 ({len(warnings)}):[/]")
            for w in warnings:
                console.print(f"  - {w}")


@app.command("list")
def list_orders(
    status: str = typer.Option("", "--status", "-s", help="按状态筛选: pending/in_progress/completed/shipped/cancelled"),
):
    """列出订单（可按状态筛选）。"""
    with get_session() as session:
        svc = OrderService(session)
        orders, total = svc.list_all(status=status or None)

        if not orders:
            console.print("[yellow]暂无订单记录[/]")
            return

        status_colors = {
            "pending": "[yellow]待开始[/]",
            "in_progress": "[blue]制作中[/]",
            "completed": "[green]已完成[/]",
            "shipped": "[magenta]已发货[/]",
            "cancelled": "[red]已取消[/]",
        }

        table = Table(title="订单列表")
        table.add_column("ID", style="dim", width=4)
        table.add_column("订单号", style="cyan")
        table.add_column("品类")
        table.add_column("客户")
        table.add_column("数量", justify="right")
        table.add_column("状态")
        table.add_column("来源")
        table.add_column("创建时间")

        for o in orders:
            table.add_row(
                str(o.id),
                o.order_number,
                o.product.name,
                o.customer_name,
                str(o.quantity),
                status_colors.get(o.status, o.status),
                o.source,
                o.created_at.strftime("%m-%d %H:%M"),
            )

        console.print(table)


@app.command("show")
def show(order_id: int = typer.Argument(..., help="订单ID")):
    """查看订单详情（含步骤进度 + 物料清单）。"""
    with get_session() as session:
        svc = OrderService(session)
        detail = svc.get_detail(order_id)

        if not detail:
            console.print(f"[red]✗ 订单不存在: ID={order_id}[/]")
            raise typer.Exit(1)

        order = detail["order"]
        product = detail["product"]
        steps = detail["steps"]
        materials = detail["materials"]

        status_colors = {
            "pending": "[yellow]待开始[/]",
            "in_progress": "[blue]制作中[/]",
            "completed": "[green]已完成[/]",
            "shipped": "[magenta]已发货[/]",
            "cancelled": "[red]已取消[/]",
        }
        step_status_icons = {
            "pending": "[dim]○[/]",
            "in_progress": "[blue]◐[/]",
            "completed": "[green]●[/]",
            "skipped": "[dim]⊘[/]",
        }

        # 订单基本信息
        info = (
            f"[bold cyan]订单: {order.order_number}[/] (ID={order.id})\n"
            f"  品类: {product.name} | 客户: {order.customer_name} | 数量: {order.quantity}\n"
            f"  状态: {status_colors.get(order.status, order.status)} | 来源: {order.source}\n"
            f"  联系方式: {order.customer_contact or '无'} | 备注: {order.notes or '无'}"
        )
        console.print(Panel(info, title="订单信息"))

        # 步骤进度
        console.print("\n[bold]制作步骤进度:[/]")
        if steps:
            for s in steps:
                icon = step_status_icons.get(s.status, "?")
                time_str = ""
                if s.completed_at:
                    time_str = f" [dim](完成于 {s.completed_at.strftime('%m-%d %H:%M')})[/]"
                elif s.started_at:
                    time_str = f" [dim](开始于 {s.started_at.strftime('%m-%d %H:%M')})[/]"
                console.print(f"  {icon} [{s.step_index}] {s.name}{time_str}")
                if s.notes:
                    console.print(f"      [dim]备注: {s.notes}[/]")
        else:
            console.print("  [dim]无步骤[/]")

        # 物料清单
        console.print("\n[bold]物料清单:[/]")
        if materials:
            table = Table(show_header=True, header_style="bold")
            table.add_column("物料ID", width=8)
            table.add_column("物料名称")
            table.add_column("所需总量", justify="right")
            table.add_column("单位")
            table.add_column("已分配")
            for om in materials:
                allocated = "[green]✓[/]" if om.is_allocated else "[dim]✗[/]"
                table.add_row(
                    str(om.material_id),
                    om.material.name,
                    f"{om.quantity_needed}",
                    om.material.unit,
                    allocated,
                )
            console.print(table)
        else:
            console.print("  [dim]无物料[/]")


@app.command("status")
def update_status(
    order_id: int = typer.Argument(..., help="订单ID"),
    status: str = typer.Argument(..., help="新状态: pending/in_progress/completed/shipped/cancelled"),
):
    """手动更新订单状态。"""
    valid = ("pending", "in_progress", "completed", "shipped", "cancelled")
    if status not in valid:
        console.print(f"[red]✗ 无效状态: {status}[/]")
        console.print(f"  可选: {', '.join(valid)}")
        raise typer.Exit(1)

    with get_session() as session:
        svc = OrderService(session)
        order = svc.update_status(order_id, status)
        if not order:
            console.print(f"[red]✗ 订单不存在: ID={order_id}[/]")
            raise typer.Exit(1)
        console.print(f"[bold green]✓[/] 订单 {order.order_number} 状态已更新为: {status}")


@app.command("delete")
def delete(
    order_id: int = typer.Argument(..., help="订单ID"),
    confirm: bool = typer.Option(False, "--yes", "-y", help="跳过确认"),
):
    """删除订单。"""
    if not confirm:
        ok = typer.confirm(f"确定要删除订单 ID={order_id} 吗？")
        if not ok:
            console.print("[yellow]已取消[/]")
            raise typer.Exit()

    with get_session() as session:
        svc = OrderService(session)
        if svc.delete(order_id):
            console.print(f"[bold green]✓[/] 订单已删除: ID={order_id}")
        else:
            console.print(f"[red]✗ 订单不存在: ID={order_id}[/]")
            raise typer.Exit(1)
