"""仪表盘聚合数据 API — 全部使用 SQL 聚合查询"""

from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session, joinedload

from ..deps import get_db
from ...models import Order, Material, Product
from ...services import MaterialService

router = APIRouter(prefix="/dashboard", tags=["仪表盘"])


@router.get("/stats")
def get_stats(db: Session = Depends(get_db)):
    """获取仪表盘顶部统计数据。"""
    try:
        status_counts = dict(
            db.execute(
                select(Order.status, func.count(Order.id)).group_by(Order.status)
            ).all()
        )
        low_stock = db.scalar(
            select(func.count(Material.id)).where(Material.stock <= Material.low_stock_threshold)
        ) or 0

        return {
            "total_orders": sum(status_counts.values()),
            "in_progress": status_counts.get("in_progress", 0),
            "completed": status_counts.get("completed", 0),
            "shipped": status_counts.get("shipped", 0),
            "pending": status_counts.get("pending", 0),
            "low_stock": low_stock,
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/order-status")
def get_order_status(db: Session = Depends(get_db)):
    """订单状态分布（饼图数据）。"""
    try:
        rows = db.execute(
            select(Order.status, func.count(Order.id)).group_by(Order.status)
        ).all()
        status_map = {
            "pending": "待开始", "in_progress": "制作中",
            "completed": "已完成", "shipped": "已发货", "cancelled": "已取消",
        }
        return [{"name": status_map.get(r[0], r[0]), "value": r[1]} for r in rows]
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/weekly-trend")
def get_weekly_trend(db: Session = Depends(get_db)):
    """本周订单趋势（真实聚合）。"""
    try:
        today = datetime.now().date()
        monday = today - timedelta(days=today.weekday())

        days_names = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
        new_orders = []
        completed_list = []

        for i in range(7):
            day = monday + timedelta(days=i)
            day_start = datetime(day.year, day.month, day.day)
            day_end = day_start + timedelta(days=1)

            new_count = db.scalar(
                select(func.count(Order.id)).where(
                    Order.created_at >= day_start, Order.created_at < day_end
                )
            ) or 0

            completed_count = db.scalar(
                select(func.count(Order.id)).where(
                    Order.status.in_(["completed", "shipped"]),
                    Order.updated_at >= day_start, Order.updated_at < day_end,
                )
            ) or 0

            new_orders.append(new_count)
            completed_list.append(completed_count)

        return {"days": days_names, "new_orders": new_orders, "completed": completed_list}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/source-distribution")
def get_source_distribution(db: Session = Depends(get_db)):
    try:
        rows = db.execute(
            select(Order.source, func.count(Order.id)).group_by(Order.source)
        ).all()
        return [{"name": r[0], "value": r[1]} for r in rows]
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/product-distribution")
def get_product_distribution(db: Session = Depends(get_db)):
    try:
        rows = db.execute(
            select(Product.name, func.count(Order.id))
            .join(Order.product)
            .group_by(Product.name)
        ).all()
        return [{"name": r[0], "value": r[1]} for r in rows]
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/summary")
def get_summary(db: Session = Depends(get_db)):
    """报表汇总数据。"""
    try:
        status_counts = dict(
            db.execute(
                select(Order.status, func.count(Order.id)).group_by(Order.status)
            ).all()
        )
        total = sum(status_counts.values())
        completed = status_counts.get("completed", 0) + status_counts.get("shipped", 0)
        cancelled = status_counts.get("cancelled", 0)
        active = status_counts.get("pending", 0) + status_counts.get("in_progress", 0)

        completion_rate = round(completed / total * 100, 1) if total > 0 else 0
        cancellation_rate = round(cancelled / total * 100, 1) if total > 0 else 0

        source_rows = db.execute(
            select(Order.source, func.count(Order.id)).group_by(Order.source)
        ).all()

        # 品类分布（JOIN）
        product_rows = db.execute(
            text("""
                SELECT p.name, COUNT(o.id) FROM orders o
                JOIN products p ON p.id = o.product_id
                GROUP BY p.name
            """)
        ).all()

        low_materials = MaterialService(db).list_low_stock()

        return {
            "total_orders": total,
            "completed": completed,
            "cancelled": cancelled,
            "active": active,
            "completion_rate": completion_rate,
            "cancellation_rate": cancellation_rate,
            "source_distribution": [{"name": r[0], "value": r[1]} for r in source_rows],
            "product_distribution": [{"name": r[0], "value": r[1]} for r in product_rows],
            "low_stock_count": len(low_materials),
            "low_stock_materials": [
                {"name": m.name, "stock": m.stock, "threshold": m.low_stock_threshold, "unit": m.unit}
                for m in low_materials
            ],
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/overdue")
def get_overdue_orders(db: Session = Depends(get_db)):
    """获取逾期订单。"""
    try:
        now = datetime.now()
        orders = list(db.scalars(
            select(Order)
            .options(joinedload(Order.product))
            .where(
                Order.due_date.isnot(None),
                Order.due_date < now,
                Order.status.in_(["pending", "in_progress"]),
            ).order_by(Order.due_date)
        ))
        return [
            {
                "id": o.id, "order_number": o.order_number,
                "product_name": o.product.name, "customer_name": o.customer_name,
                "due_date": o.due_date.isoformat() if o.due_date else None,
                "status": o.status,
            }
            for o in orders
        ]
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/cost-analysis")
def get_cost_analysis(db: Session = Depends(get_db)):
    """成本分析：按品类的成本、售价、毛利。"""
    try:
        rows = db.execute(text("""
            SELECT
                p.name,
                COALESCE(SUM(om.quantity_needed * m.unit_price), 0) AS total_cost,
                COALESCE(SUM(o.selling_price * o.quantity), 0) AS total_revenue,
                COUNT(DISTINCT o.id) AS order_count
            FROM orders o
            JOIN products p ON p.id = o.product_id
            LEFT JOIN order_materials om ON om.order_id = o.id
            LEFT JOIN materials m ON m.id = om.material_id
            WHERE o.status NOT IN ('cancelled')
            GROUP BY p.name
        """)).all()

        return [
            {
                "product_name": r[0],
                "total_cost": round(float(r[1] or 0), 2),
                "total_revenue": round(float(r[2] or 0), 2),
                "profit": round(float(r[2] or 0) - float(r[1] or 0), 2),
                "order_count": r[3],
            }
            for r in rows
        ]
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
