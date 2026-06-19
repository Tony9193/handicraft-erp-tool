"""步骤进度管理命令"""

import typer
from rich.console import Console
from rich.table import Table

from ..database import get_session
from ..services import StepService

app = typer.Typer(help="步骤进度管理：查看、推进、待处理提醒")
console = Console()


@app.command("list")
def list_steps(order_id: int = typer.Argument(..., help="订单ID")):
    """查看订单的所有步骤。"""
    with get_session() as session:
        svc = StepService(session)
        steps = svc.list_steps(order_id)

        if not steps:
            console.print(f"[yellow]订单 ID={order_id} 无步骤记录[/]")
            return

        step_status_icons = {
            "pending": "[dim]○ 待开始[/]",
            "in_progress": "[blue]◐ 进行中[/]",
            "completed": "[green]● 已完成[/]",
            "skipped": "[dim]⊘ 已跳过[/]",
        }

        table = Table(title=f"订单 ID={order_id} 步骤进度")
        table.add_column("#", style="dim", width=4)
        table.add_column("步骤名称", style="cyan")
        table.add_column("状态")
        table.add_column("开始时间")
        table.add_column("完成时间")
        table.add_column("备注")

        for s in steps:
            table.add_row(
                str(s.step_index),
                s.name,
                step_status_icons.get(s.status, s.status),
                s.started_at.strftime("%m-%d %H:%M") if s.started_at else "-",
                s.completed_at.strftime("%m-%d %H:%M") if s.completed_at else "-",
                s.notes or "",
            )

        console.print(table)


@app.command("advance")
def advance(
    order_id: int = typer.Argument(..., help="订单ID"),
    notes: str = typer.Option("", "--notes", "-n", help="步骤备注"),
):
    """推进订单步骤进度。

    第一次调用：开始第一个步骤（pending → in_progress）
    后续调用：完成当前步骤，自动开始下一步（in_progress → completed → 下一步骤 in_progress）
    最后一步完成：订单状态自动变为 completed
    """
    with get_session() as session:
        svc = StepService(session)
        try:
            result = svc.advance(order_id, notes=notes or None)
        except ValueError as e:
            console.print(f"[red]✗ {e}[/]")
            raise typer.Exit(1)

        console.print(f"[bold green]✓[/] {result['message']}")
        console.print(f"  订单状态: {result['order_status']}")

        if result["completed_step"]:
            console.print(f"  已完成: {result['completed_step']}")
        if result["next_step"]:
            console.print(f"  当前/下一步: {result['next_step']}")


@app.command("pending")
def pending():
    """查看所有待处理步骤（提醒创作者下一步该做什么）。"""
    with get_session() as session:
        svc = StepService(session)
        pending_list = svc.list_pending_steps()

        if not pending_list:
            console.print("[green]✓ 没有待处理的步骤，全部订单已完成！[/]")
            return

        console.print("[bold yellow]📋 待处理步骤提醒[/]\n")

        table = Table(show_header=True, header_style="bold")
        table.add_column("订单ID", style="dim", width=6)
        table.add_column("订单号", style="cyan")
        table.add_column("品类")
        table.add_column("客户")
        table.add_column("步骤#", justify="right")
        table.add_column("步骤名称")
        table.add_column("步骤状态")

        for p in pending_list:
            status_str = "[blue]进行中[/]" if p["step_status"] == "in_progress" else "[yellow]待开始[/]"
            table.add_row(
                str(p["order_id"]),
                p["order_number"],
                p["product_name"],
                p["customer_name"],
                str(p["step_index"]),
                p["step_name"],
                status_str,
            )

        console.print(table)
        console.print(f"\n[dim]共 {len(pending_list)} 个待处理步骤[/]")
