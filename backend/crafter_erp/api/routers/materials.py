"""物料库存 API"""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..deps import get_db
from ...schemas import MaterialCreate, MaterialUpdate
from ...services import MaterialService

router = APIRouter(prefix="/materials", tags=["物料库存"])


class StockAdjust(BaseModel):
    delta: float


@router.get("")
def list_materials(db: Session = Depends(get_db)):
    """获取所有物料。"""
    svc = MaterialService(db)
    materials = svc.list_all()
    return [
        {
            "id": m.id,
            "name": m.name,
            "unit": m.unit,
            "stock": m.stock,
            "low_stock_threshold": m.low_stock_threshold,
            "unit_price": m.unit_price,
            "remark": m.remark,
        }
        for m in materials
    ]


@router.get("/{material_id}")
def get_material(material_id: int, db: Session = Depends(get_db)):
    svc = MaterialService(db)
    m = svc.get(material_id)
    if not m:
        raise HTTPException(status_code=404, detail="物料不存在")
    return {
        "id": m.id, "name": m.name, "unit": m.unit,
        "stock": m.stock, "low_stock_threshold": m.low_stock_threshold,
        "unit_price": m.unit_price, "remark": m.remark,
    }


@router.post("")
def create_material(data: MaterialCreate, db: Session = Depends(get_db)):
    try:
        m = MaterialService(db).create(data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    db.commit()
    return {"id": m.id, "name": m.name, "stock": m.stock, "unit": m.unit}


@router.put("/{material_id}")
def update_material(material_id: int, data: MaterialUpdate, db: Session = Depends(get_db)):
    svc = MaterialService(db)
    try:
        m = svc.update(material_id, data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if not m:
        raise HTTPException(status_code=404, detail="物料不存在")
    db.commit()
    return {"id": m.id, "name": m.name, "stock": m.stock}


@router.post("/{material_id}/stock")
def adjust_stock(material_id: int, data: StockAdjust, db: Session = Depends(get_db)):
    if data.delta == 0:
        raise HTTPException(status_code=400, detail="delta 不能为 0")
    try:
        m = MaterialService(db).adjust_stock(material_id, data.delta)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if not m:
        raise HTTPException(status_code=404, detail="物料不存在")
    db.commit()
    return {"id": m.id, "name": m.name, "stock": m.stock}


@router.delete("/{material_id}")
def delete_material(material_id: int, db: Session = Depends(get_db)):
    svc = MaterialService(db)
    try:
        if not svc.delete(material_id):
            raise HTTPException(status_code=404, detail="物料不存在")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    db.commit()
    return {"message": "物料已删除"}