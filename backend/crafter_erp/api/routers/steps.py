"""步骤进度 API"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..deps import get_db
from ...services import StepService

router = APIRouter(prefix="/steps", tags=["步骤进度"])


@router.get("/pending")
def get_pending_steps(db: Session = Depends(get_db)):
    """获取所有待处理步骤。"""
    svc = StepService(db)
    return svc.list_pending_steps()


@router.post("/{order_id}/advance")
def advance_step(order_id: int, db: Session = Depends(get_db)):
    """推进指定订单的步骤。"""
    svc = StepService(db)
    try:
        result = svc.advance(order_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    db.commit()
    return result
