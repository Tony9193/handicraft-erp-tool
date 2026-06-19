"""数据导出 API"""

import csv
import io

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from ..deps import get_db
from ...models import Order, Material

router = APIRouter(prefix="/export", tags=["数据导出"])


@router.get("/orders")
def export_orders(db: Session = Depends(get_db)):
    orders = list(db.scalars(
        select(Order).options(joinedload(Order.product)).order_by(Order.created_at.desc())
    ))
    output = io.StringIO()
    output.write('\ufeff')  # BOM for Excel UTF-8
    writer = csv.writer(output)
    writer.writerow(["ID", "订单号", "品类", "客户姓名", "数量", "状态", "来源", "售价", "截止日期", "备注", "创建时间", "更新时间"])
    for o in orders:
        writer.writerow([
            o.id, o.order_number, o.product.name, o.customer_name,
            o.quantity, o.status, o.source,
            o.selling_price or "", o.due_date.isoformat() if o.due_date else "",
            o.notes or "", o.created_at.isoformat(), o.updated_at.isoformat(),
        ])
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=orders_export.csv"},
    )


@router.get("/materials")
def export_materials(db: Session = Depends(get_db)):
    materials = list(db.scalars(select(Material).order_by(Material.id)))
    output = io.StringIO()
    output.write('\ufeff')
    writer = csv.writer(output)
    writer.writerow(["ID", "名称", "单位", "库存", "预警阈值", "单价", "备注"])
    for m in materials:
        writer.writerow([
            m.id, m.name, m.unit, m.stock, m.low_stock_threshold,
            m.unit_price or "", m.remark or "",
        ])
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=materials_export.csv"},
    )