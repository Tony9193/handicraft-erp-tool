"""品类仪表盘 API — 每个品类独立的项目视图"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import case, func, select, text
from sqlalchemy.orm import Session

from ..deps import get_db
from ...models import Order, OrderStep, OrderMaterial, Material, Product
from ...services import ProductService

router = APIRouter(prefix="/product-dashboard", tags=["品类仪表盘"])


@router.get("/{product_id}")
def get_product_dashboard(product_id: int, db: Session = Depends(get_db)):
    """获取单品类仪表盘数据。"""
    product = ProductService(db).get(product_id)
    if not product:
        raise HTTPException(status_code=404, detail="品类不存在")

    # 订单统计
    status_counts = dict(
        db.execute(
            select(Order.status, func.count(Order.id))
            .where(Order.product_id == product_id)
            .group_by(Order.status)
        ).all()
    )
    total = sum(status_counts.values())
    completed = status_counts.get("completed", 0) + status_counts.get("shipped", 0)
    completion_rate = round(completed / total * 100, 1) if total > 0 else 0

    return {
        "product": {
            "id": product.id, "name": product.name, "description": product.description,
            "default_steps": ProductService(db).get_default_steps(product),
        },
        "stats": {
            "total_orders": total,
            "pending": status_counts.get("pending", 0),
            "in_progress": status_counts.get("in_progress", 0),
            "completed": completed,
            "cancelled": status_counts.get("cancelled", 0),
            "completion_rate": completion_rate,
        },
    }


@router.get("/{product_id}/flowchart")
def get_product_flowchart(product_id: int, db: Session = Depends(get_db)):
    """返回该品类步骤进度统计，用于 Mermaid 流程图渲染。"""
    product = ProductService(db).get(product_id)
    if not product:
        raise HTTPException(status_code=404, detail="品类不存在")

    steps = ProductService(db).get_default_steps(product)
    stats = {s: {"completed": 0, "in_progress": 0, "pending": 0} for s in steps}

    rows = db.execute(
        select(OrderStep.name, OrderStep.status, func.count(OrderStep.id))
        .join(Order, OrderStep.order_id == Order.id)
        .where(Order.product_id == product_id)
        .group_by(OrderStep.name, OrderStep.status)
    ).all()

    for name, status, count in rows:
        if name in stats:
            stats[name][status] = count

    total_orders = db.scalar(
        select(func.count(Order.id)).where(Order.product_id == product_id)
    ) or 0

    return {"steps": steps, "stats": stats, "total_orders": total_orders}


@router.get("/{product_id}/material-consumption")
def get_material_consumption(product_id: int, db: Session = Depends(get_db)):
    """汇总该品类所有订单的物料消耗。"""
    rows = db.execute(
        select(
            Material.name, Material.unit,
            func.sum(OrderMaterial.quantity_needed),
            func.sum(case([(OrderMaterial.is_allocated, OrderMaterial.quantity_needed)], else_=0)),
        )
        .join(Order, OrderMaterial.order_id == Order.id)
        .join(Material, OrderMaterial.material_id == Material.id)
        .where(Order.product_id == product_id)
        .group_by(Material.id)
    ).all()

    return [
        {
            "name": r[0], "unit": r[1],
            "total_needed": round(float(r[2] or 0), 2),
            "allocated": round(float(r[3] or 0), 2),
        }
        for r in rows
    ]


@router.get("/{product_id}/orders")
def get_product_orders(product_id: int, limit: int = 10, db: Session = Depends(get_db)):
    """获取该品类最近订单。"""
    orders = list(db.scalars(
        select(Order)
        .where(Order.product_id == product_id)
        .order_by(Order.created_at.desc())
        .limit(limit)
    ))

    return [
        {
            "id": o.id, "order_number": o.order_number,
            "customer_name": o.customer_name, "quantity": o.quantity,
            "status": o.status, "created_at": o.created_at.isoformat(),
        }
        for o in orders
    ]