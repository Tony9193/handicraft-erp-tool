"""手工艺品品类服务"""

import json
from typing import List, Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import Product, ProductMaterial, Material, Order
from ..schemas import ProductCreate, ProductUpdate


class ProductService:
    """品类模板管理：创建品类、设定默认步骤、关联物料模板。"""

    def __init__(self, session: Session):
        self.session = session

    def create(self, data: ProductCreate) -> Product:
        product = Product(
            name=data.name,
            description=data.description,
            default_steps=json.dumps(data.default_steps, ensure_ascii=False),
        )
        self.session.add(product)
        self.session.flush()
        return product

    def get(self, product_id: int) -> Optional[Product]:
        return self.session.get(Product, product_id)

    def update(self, product_id: int, data: ProductUpdate) -> Optional[Product]:
        product = self.get(product_id)
        if not product:
            return None
        if data.name is not None:
            product.name = data.name
        if data.description is not None:
            product.description = data.description
        if data.default_steps is not None:
            self.set_default_steps(product.id, data.default_steps)
        self.session.flush()
        self.session.refresh(product)
        return product

    def get_by_name(self, name: str) -> Optional[Product]:
        return self.session.scalar(select(Product).where(Product.name == name))

    def list_all(self) -> List[Product]:
        return list(self.session.scalars(select(Product).order_by(Product.id)))

    def get_default_steps(self, product: Product) -> List[str]:
        """解析品类的默认步骤列表。"""
        return json.loads(product.default_steps) if product.default_steps else []

    def set_default_steps(self, product_id: int, steps: List[str]) -> Optional[Product]:
        product = self.get(product_id)
        if not product:
            return None
        product.default_steps = json.dumps(steps, ensure_ascii=False)
        self.session.flush()
        return product

    def add_material(
        self, product_id: int, material_id: int, quantity_per_unit: float
    ) -> Optional[ProductMaterial]:
        """关联物料模板（单件用量）。"""
        product = self.get(product_id)
        material = self.session.get(Material, material_id)
        if not product or not material:
            return None
        # 若已存在则更新用量
        link = self.session.scalar(
            select(ProductMaterial).where(
                ProductMaterial.product_id == product_id,
                ProductMaterial.material_id == material_id,
            )
        )
        if link:
            link.quantity_per_unit = quantity_per_unit
        else:
            link = ProductMaterial(
                product_id=product_id,
                material_id=material_id,
                quantity_per_unit=quantity_per_unit,
            )
            self.session.add(link)
        self.session.flush()
        return link

    def get_materials(self, product_id: int) -> List[ProductMaterial]:
        """获取品类关联的物料模板列表。"""
        return list(
            self.session.scalars(
                select(ProductMaterial).where(ProductMaterial.product_id == product_id)
            )
        )

    def delete(self, product_id: int) -> bool:
        """删除品类，检查是否有关联订单。"""
        product = self.get(product_id)
        if not product:
            return False
        order_count = self.session.scalar(
            select(func.count(Order.id)).where(Order.product_id == product_id)
        )
        if order_count and order_count > 0:
            raise ValueError(
                f"品类「{product.name}」下有 {order_count} 个订单，无法删除"
            )
        self.session.delete(product)
        self.session.flush()
        return True
