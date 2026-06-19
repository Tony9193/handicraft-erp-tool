"""通知聚合 API"""

from datetime import datetime, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from ..deps import get_db
from ...models import Order, Material, OrderStep

router = APIRouter(prefix="/notifications", tags=["通知"])


def _now_naive():
    return datetime.now()


@router.get("")
def get_notifications(db: Session = Depends(get_db)):
    notifications = []

    # 1. 逾期订单
    overdue = list(db.scalars(
        select(Order).options(joinedload(Order.product)).where(
            Order.due_date.isnot(None),
            Order.due_date < _now_naive(),
            Order.status.in_(["pending", "in_progress"]),
        ).order_by(Order.due_date)
    ))
    for o in overdue:
        notifications.append({
            "type": "overdue",
            "level": "danger",
            "message": f"订单 {o.order_number}（{o.product.name}）已逾期",
            "order_id": o.id,
        })

    # 2. 低库存物料
    low_materials = list(db.scalars(
        select(Material).where(Material.stock <= Material.low_stock_threshold)
    ))
    for m in low_materials:
        notifications.append({
            "type": "low_stock",
            "level": "warning",
            "message": f"物料 {m.name} 库存不足：{m.stock}{m.unit}（阈值 {m.low_stock_threshold}{m.unit}）",
            "material_id": m.id,
        })

    # 3. 待处理步骤数
    pending_count = db.scalar(
        select(func.count(OrderStep.id)).where(
            OrderStep.status.in_(["pending", "in_progress"]),
            OrderStep.order.has(Order.status.in_(["pending", "in_progress"])),
        )
    ) or 0
    if pending_count > 0:
        notifications.append({
            "type": "pending_steps",
            "level": "info",
            "message": f"当前有 {pending_count} 个待处理步骤",
            "count": pending_count,
        })

    # 4. 今日完成数
    today = _now_naive().replace(hour=0, minute=0, second=0, microsecond=0)
    tomorrow = today + timedelta(days=1)
    today_completed = db.scalar(
        select(func.count(Order.id)).where(
            Order.status.in_(["completed", "shipped"]),
            Order.updated_at >= today,
            Order.updated_at < tomorrow,
        )
    ) or 0
    if today_completed > 0:
        notifications.append({
            "type": "today_completed",
            "level": "success",
            "message": f"今日已完成 {today_completed} 个订单",
            "count": today_completed,
        })

    return {"notifications": notifications, "count": len(notifications)}