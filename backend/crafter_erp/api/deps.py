"""FastAPI 依赖注入。

提供数据库会话依赖，所有 API 路由共享同一套 Service 层。
"""

from typing import Generator

from fastapi import Depends
from sqlalchemy.orm import Session

from ..database import SessionLocal


def get_db() -> Generator[Session, None, None]:
    """FastAPI 依赖：每个请求一个数据库会话。"""
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
