"""品类模板 API"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..deps import get_db
from ...schemas import ProductCreate, ProductUpdate
from ...services import ProductService

router = APIRouter(prefix="/products", tags=["品类模板"])


@router.get("")
def list_products(db: Session = Depends(get_db)):
    svc = ProductService(db)
    return [
        {
            "id": p.id, "name": p.name, "description": p.description,
            "default_steps": svc.get_default_steps(p),
        }
        for p in svc.list_all()
    ]


@router.get("/{product_id}")
def get_product(product_id: int, db: Session = Depends(get_db)):
    svc = ProductService(db)
    product = svc.get(product_id)
    if not product:
        raise HTTPException(status_code=404, detail="品类不存在")
    return {
        "id": product.id, "name": product.name, "description": product.description,
        "default_steps": svc.get_default_steps(product),
        "materials": [{
            "material_id": m.material_id, "material_name": m.material.name,
            "quantity_per_unit": m.quantity_per_unit, "unit": m.material.unit,
        } for m in svc.get_materials(product_id)],
    }


@router.post("")
def create_product(data: ProductCreate, db: Session = Depends(get_db)):
    try:
        p = ProductService(db).create(data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    db.commit()
    return {"id": p.id, "name": p.name}


@router.put("/{product_id}")
def update_product(product_id: int, data: ProductUpdate, db: Session = Depends(get_db)):
    svc = ProductService(db)
    try:
        p = svc.update(product_id, data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if not p:
        raise HTTPException(status_code=404, detail="品类不存在")
    db.commit()
    return {"id": p.id, "name": p.name}


@router.delete("/{product_id}")
def delete_product(product_id: int, db: Session = Depends(get_db)):
    svc = ProductService(db)
    try:
        if not svc.delete(product_id):
            raise HTTPException(status_code=404, detail="品类不存在")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    db.commit()
    return {"message": "品类已删除"}


@router.post("/{product_id}/materials")
def add_material(product_id: int, material_id: int, quantity_per_unit: float, db: Session = Depends(get_db)):
    if quantity_per_unit <= 0:
        raise HTTPException(status_code=400, detail="quantity_per_unit 必须大于 0")
    svc = ProductService(db)
    try:
        link = svc.add_material(product_id, material_id, quantity_per_unit)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if not link:
        raise HTTPException(status_code=404, detail="品类或物料不存在")
    db.commit()
    return {"product_id": product_id, "material_id": material_id, "quantity_per_unit": quantity_per_unit}