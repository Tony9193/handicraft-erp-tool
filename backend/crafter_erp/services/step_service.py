"""步骤服务 — 制作进度跟踪与提醒。

核心操作：
- advance: 确认当前步骤完成 → 自动开始下一步 → 全部完成时更新订单状态
- pending: 查询所有待处理步骤（提醒创作者下一步该做什么）
"""

from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from ..models import Order, OrderStep


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class StepService:
    """订单制作步骤的进度管理。"""

    def __init__(self, session: Session):
        self.session = session

    def list_steps(self, order_id: int) -> List[OrderStep]:
        return list(
            self.session.scalars(
                select(OrderStep)
                .where(OrderStep.order_id == order_id)
                .order_by(OrderStep.step_index)
            )
        )

    def get_current_step(self, order_id: int) -> Optional[OrderStep]:
        """获取当前活跃步骤：第一个非 completed 的步骤。"""
        steps = self.list_steps(order_id)
        for step in steps:
            if step.status in ("pending", "in_progress"):
                return step
        return None

    def advance(self, order_id: int, notes: Optional[str] = None) -> dict:
        """推进步骤进度。

        逻辑：
        1. 找到当前活跃步骤（pending / in_progress）
        2. 若为 pending → 标记为 in_progress（开始制作）
        3. 若为 in_progress → 标记为 completed，自动开始下一步
        4. 全部步骤完成 → 订单状态更新为 completed

        返回 dict: {completed_step, next_step, order_status, message}
        """
        order = self.session.get(Order, order_id)
        if not order:
            raise ValueError(f"订单不存在: id={order_id}")

        if order.status in ("completed", "shipped", "cancelled"):
            raise ValueError(f"订单已结束，无法推进: 状态={order.status}")

        current = self.get_current_step(order_id)
        if not current:
            return {
                "completed_step": None,
                "next_step": None,
                "order_status": order.status,
                "message": "没有待处理的步骤",
            }

        result = {
            "completed_step": None,
            "next_step": None,
            "order_status": order.status,
            "message": "",
        }

        if current.status == "pending":
            current.status = "in_progress"
            current.started_at = _now()
            if notes:
                current.notes = notes
            if order.status == "pending":
                order.status = "in_progress"
            result["next_step"] = current.name
            result["order_status"] = order.status
            result["message"] = f"已开始步骤: {current.name}"
        elif current.status == "in_progress":
            current.status = "completed"
            current.completed_at = _now()
            if notes:
                current.notes = notes
            result["completed_step"] = current.name

            steps = self.list_steps(order_id)
            next_step = None
            for s in steps:
                if s.step_index > current.step_index and s.status == "pending":
                    next_step = s
                    break

            if next_step:
                next_step.status = "in_progress"
                next_step.started_at = _now()
                result["next_step"] = next_step.name
                result["order_status"] = "in_progress"
                result["message"] = (
                    f"已完成步骤: {current.name} → 自动开始下一步: {next_step.name}"
                )
            else:
                order.status = "completed"
                result["order_status"] = "completed"
                result["message"] = f"已完成步骤: {current.name} → 全部步骤完成，订单已完成!"

        self.session.flush()
        return result

    def list_pending_steps(self) -> List[dict]:
        """查询所有订单的待处理步骤（单次 JOIN 查询，避免 N+1）。"""
        results = self.session.execute(
            select(Order, OrderStep)
            .options(joinedload(Order.product))
            .join(OrderStep, OrderStep.order_id == Order.id)
            .where(
                Order.status.in_(["pending", "in_progress"]),
                OrderStep.status.in_(["pending", "in_progress"]),
            )
            .order_by(Order.id, OrderStep.step_index)
        ).all()

        seen = set()
        pending = []
        for order, step in results:
            if order.id not in seen:
                seen.add(order.id)
                pending.append({
                    "order_id": order.id,
                    "order_number": order.order_number,
                    "product_name": order.product.name,
                    "customer_name": order.customer_name,
                    "step_index": step.step_index,
                    "step_name": step.name,
                    "step_status": step.status,
                })
        return pending