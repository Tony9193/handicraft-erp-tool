"""数据库管理命令"""

import typer
from rich.console import Console
from rich.table import Table

from ..database import engine, Base, init_db

app = typer.Typer(help="数据库管理：初始化、重置、查看表结构")
console = Console()


@app.command("init")
def init():
    """初始化数据库（创建所有表，幂等操作）。"""
    init_db()
    console.print("[bold green]✓[/] 数据库初始化完成")


@app.command("reset")
def reset(
    confirm: bool = typer.Option(False, "--yes", "-y", help="跳过确认提示"),
):
    """重置数据库（删除所有表后重建，数据将丢失！）。"""
    if not confirm:
        ok = typer.confirm("⚠ 此操作将删除所有数据，确定要重置吗？")
        if not ok:
            console.print("[yellow]已取消[/]")
            raise typer.Exit()

    from .. import models  # noqa: F401

    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    console.print("[bold green]✓[/] 数据库已重置")


@app.command("tables")
def tables():
    """查看数据库中的所有表。"""
    from .. import models  # noqa: F401

    table = Table(title="数据库表结构")
    table.add_column("表名", style="cyan")
    table.add_column("列", style="white")

    for table_name, table_obj in Base.metadata.tables.items():
        columns = ", ".join(
            f"{c.name}({c.type})" for c in table_obj.columns
        )
        table.add_row(table_name, columns)

    console.print(table)
