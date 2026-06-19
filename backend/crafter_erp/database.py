"""数据库引擎与会话管理。

使用 SQLAlchemy 2.0 风格，提供：
- engine: 全局引擎
- SessionLocal: 会话工厂
- Base: ORM 声明基类
- get_session(): 便捷获取会话的上下文管理器
"""

from contextlib import contextmanager
from typing import Generator

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from .config import DATABASE_URL

engine = create_engine(
    DATABASE_URL,
    echo=False,           # 调试时可改为 True 查看 SQL
    future=True,
    connect_args={"check_same_thread": False},  # SQLite 专用
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    """ORM 声明基类"""
    pass


@contextmanager
def get_session() -> Generator[Session, None, None]:
    """便捷会话上下文管理器，自动提交 / 回滚 / 关闭。"""
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def _migrate_columns() -> None:
    """自动为已存在的表添加模型中新增但数据库中缺失的列（SQLite 友好）。"""
    inspector = inspect(engine)
    with engine.begin() as conn:
        for table_name, table in Base.metadata.tables.items():
            if not inspector.has_table(table_name):
                continue
            existing_columns = {col["name"] for col in inspector.get_columns(table_name)}
            for column in table.columns:
                if column.name in existing_columns:
                    continue
                # 仅支持可空或有默认值的列，避免 NOT NULL 无默认值失败
                if not column.nullable and column.default is None:
                    continue
                column_type = column.type.compile(dialect=engine.dialect)
                sql = f"ALTER TABLE {table_name} ADD COLUMN {column.name} {column_type}"
                if column.nullable is False and column.default is not None:
                    default_value = column.default.arg
                    sql += f" DEFAULT {default_value}"
                sql += " NULL" if column.nullable else " NOT NULL"
                try:
                    conn.execute(text(sql))
                except Exception:
                    # 忽略不支持的列迁移（如主键、外键约束），避免启动失败
                    pass


def init_db() -> None:
    """创建所有表（幂等操作），并自动补齐模型新增列。"""
    # 确保所有模型被导入，以便 Base.metadata 包含它们
    from . import models  # noqa: F401

    Base.metadata.create_all(engine)
    _migrate_columns()
