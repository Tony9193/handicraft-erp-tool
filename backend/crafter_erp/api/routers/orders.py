"""订单 API"""

import io
from typing import List, Literal, Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from ..deps import get_db
from ...models import Order, OrderMaterial, OrderStep
from ...schemas import OrderCreate
from ...services import OrderService

router = APIRouter(prefix="/orders", tags=["订单"])


def _compute_step_info(steps: list) -> dict:
    """根据已加载的步骤列表计算当前步骤信息（纯计算，无 DB 查询）。"""
    if not steps:
        return {"current_step": None, "current_step_index": 0, "total_steps": 0, "progress": 0}
    total = len(steps)
    completed = sum(1 for s in steps if s.status == "completed")
    current = None
    for s in steps:
        if s.status in ("pending", "in_progress"):
            current = s
            break
    return {
        "current_step": current.name if current else None,
        "current_step_index": current.step_index if current else total,
        "total_steps": total,
        "progress": round(completed / total * 100) if total > 0 else 0,
    }


def _get_current_step_info(db: Session, order_id: int) -> dict:
    steps = list(
        db.scalars(
            select(OrderStep)
            .where(OrderStep.order_id == order_id)
            .order_by(OrderStep.step_index)
        )
    )
    return _compute_step_info(steps)


@router.get("")
def list_orders(
    status: Optional[str] = None,
    product_id: Optional[int] = None,
    search: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """获取订单列表，支持搜索、筛选、分页。"""
    svc = OrderService(db)
    try:
        orders, total = svc.list_all(status=status, product_id=product_id, search=search, page=page, page_size=page_size)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # 批量预加载所有订单的步骤，避免逐订单查询导致 N+1
    order_ids = [o.id for o in orders]
    steps_by_order: dict = {}
    if order_ids:
        all_steps = list(
            db.scalars(
                select(OrderStep)
                .where(OrderStep.order_id.in_(order_ids))
                .order_by(OrderStep.order_id, OrderStep.step_index)
            )
        )
        for s in all_steps:
            steps_by_order.setdefault(s.order_id, []).append(s)

    items = []
    for o in orders:
        step_info = _compute_step_info(steps_by_order.get(o.id, []))
        items.append({
            "id": o.id,
            "order_number": o.order_number,
            "product_id": o.product_id,
            "product_name": o.product.name,
            "customer_name": o.customer_name,
            "customer_contact": o.customer_contact,
            "quantity": o.quantity,
            "status": o.status,
            "source": o.source,
            "due_date": o.due_date.isoformat() if o.due_date else None,
            "selling_price": o.selling_price,
            "notes": o.notes,
            "created_at": o.created_at.isoformat(),
            "updated_at": o.updated_at.isoformat(),
            "current_step": step_info["current_step"],
            "current_step_index": step_info["current_step_index"],
            "total_steps": step_info["total_steps"],
            "progress": step_info["progress"],
        })

    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, (total + page_size - 1) // page_size) if total > 0 else 1,
    }


@router.get("/{order_id}")
def get_order(order_id: int, db: Session = Depends(get_db)):
    """获取订单详情（含步骤和物料）。"""
    # 预加载关联数据，避免后续访问 order.product / m.material 时产生 N+1
    db.scalar(
        select(Order)
        .options(
            joinedload(Order.product),
            joinedload(Order.materials).joinedload(OrderMaterial.material),
        )
        .where(Order.id == order_id)
    )
    svc = OrderService(db)
    try:
        detail = svc.get_detail(order_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if not detail:
        raise HTTPException(status_code=404, detail="订单不存在")

    order = detail["order"]
    return {
        "id": order.id,
        "order_number": order.order_number,
        "product_id": order.product_id,
        "product_name": order.product.name,
        "customer_name": order.customer_name,
        "customer_contact": order.customer_contact,
        "quantity": order.quantity,
        "status": order.status,
        "source": order.source,
        "due_date": order.due_date.isoformat() if order.due_date else None,
        "selling_price": order.selling_price,
        "notes": order.notes,
        "created_at": order.created_at.isoformat(),
        "steps": [
            {
                "id": s.id,
                "step_index": s.step_index,
                "name": s.name,
                "status": s.status,
                "started_at": s.started_at.isoformat() if s.started_at else None,
                "completed_at": s.completed_at.isoformat() if s.completed_at else None,
                "notes": s.notes,
            }
            for s in detail["steps"]
        ],
        "materials": [
            {
                "id": m.id,
                "material_id": m.material_id,
                "material_name": m.material.name,
                "unit": m.material.unit,
                "quantity_needed": m.quantity_needed,
                "is_allocated": m.is_allocated,
            }
            for m in detail["materials"]
        ],
    }


@router.post("")
def create_order(data: OrderCreate, db: Session = Depends(get_db)):
    """创建订单。"""
    svc = OrderService(db)
    try:
        result = svc.create(data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    db.commit()
    order = result["order"]
    return {
        "id": order.id,
        "order_number": order.order_number,
        "product_name": order.product.name,
        "customer_name": order.customer_name,
        "quantity": order.quantity,
        "status": order.status,
        "warnings": result.get("warnings", []),
    }


class StatusUpdate(BaseModel):
    status: Literal["pending", "in_progress", "completed", "shipped", "cancelled"]


@router.put("/{order_id}/status")
def update_status(order_id: int, data: StatusUpdate, db: Session = Depends(get_db)):
    """更新订单状态。"""
    svc = OrderService(db)
    try:
        order = svc.update_status(order_id, data.status)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if not order:
        raise HTTPException(status_code=404, detail="订单不存在")
    db.commit()
    return {"id": order.id, "status": order.status}


@router.delete("/{order_id}")
def delete_order(order_id: int, db: Session = Depends(get_db)):
    """删除订单（回退已分配物料库存）。"""
    svc = OrderService(db)
    try:
        if not svc.delete(order_id):
            raise HTTPException(status_code=404, detail="订单不存在")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    db.commit()
    return {"message": "订单已删除"}


class BatchStatusUpdate(BaseModel):
    order_ids: List[int]
    status: Literal["pending", "in_progress", "completed", "shipped", "cancelled"]


@router.post("/batch-status")
def batch_update_status(data: BatchStatusUpdate, db: Session = Depends(get_db)):
    """批量更新订单状态。状态值由 Literal 校验，非法状态在请求阶段即被拒绝。"""
    svc = OrderService(db)
    succeeded: List[int] = []
    failed: List[dict] = []
    for oid in data.order_ids:
        try:
            order = svc.update_status(oid, data.status)
        except ValueError as e:
            failed.append({"order_id": oid, "reason": str(e)})
            continue
        if not order:
            failed.append({"order_id": oid, "reason": "订单不存在"})
        else:
            succeeded.append(order.id)
    db.commit()
    return {
        "success_count": len(succeeded),
        "succeeded": succeeded,
        "failed": failed,
    }


class CsvImportFailure(BaseModel):
    row: int
    reason: str


class CsvImportResult(BaseModel):
    success_count: int
    failed_count: int
    warnings: List[str]
    failures: List[CsvImportFailure]


MAX_CSV_SIZE = 10 * 1024 * 1024


@router.post("/import-csv", response_model=CsvImportResult)
def import_orders_csv(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """批量导入 CSV 订单。"""
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="仅支持 .csv 文件")

    content_length = file.headers.get("content-length")
    if content_length and int(content_length) > MAX_CSV_SIZE:
        raise HTTPException(status_code=400, detail="文件大小超过 10MB 限制")

    try:
        content = file.file.read()
        if len(content) > MAX_CSV_SIZE:
            raise HTTPException(status_code=400, detail="文件大小超过 10MB 限制")

        try:
            csv_text = content.decode("utf-8")
        except UnicodeDecodeError:
            csv_text = content.decode("gbk")

        # 去除 UTF-8 BOM，避免表头解析异常
        if csv_text.startswith("\ufeff"):
            csv_text = csv_text[1:]

        svc = OrderService(db)
        result = svc.import_csv(csv_text)
        db.commit()
        return result
    except ValueError as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"导入失败: {str(e)}")
