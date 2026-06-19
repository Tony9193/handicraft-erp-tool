"""物料库存服务"""

from typing import List, Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import Material, OrderMaterial
from ..schemas import MaterialCreate, MaterialUpdate


class MaterialService:
    """物料库存的增删改查 + 低库存预警。"""

    def __init__(self, session: Session):
        self.session = session

    def create(self, data: MaterialCreate) -> Material:
        # 检查重名
        existing = self.session.scalar(
            select(Material).where(Material.name == data.name)
        )
        if existing:
            raise ValueError(f"物料名称已存在: {data.name}")

        material = Material(
            name=data.name,
            unit=data.unit,
            stock=data.stock,
            low_stock_threshold=data.low_stock_threshold,
            unit_price=data.unit_price,
            remark=data.remark,
        )
        self.session.add(material)
        self.session.flush()
        return material

    def get(self, material_id: int) -> Optional[Material]:
        return self.session.get(Material, material_id)

    def list_all(self) -> List[Material]:
        return list(self.session.scalars(select(Material).order_by(Material.id)))

    def list_low_stock(self) -> List[Material]:
        """返回库存低于预警阈值的物料。"""
        stmt = select(Material).where(Material.stock <= Material.low_stock_threshold)
        return list(self.session.scalars(stmt))

    def update(self, material_id: int, data: MaterialUpdate) -> Optional[Material]:
        material = self.get(material_id)
        if not material:
            return None
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(material, field, value)
        self.session.flush()
        return material

    def adjust_stock(self, material_id: int, delta: float) -> Optional[Material]:
        """增减库存（delta 可正可负），禁止扣减至负数。"""
        material = self.get(material_id)
        if not material:
            return None
        if material.stock + delta < 0:
            raise ValueError(
                f"库存不足，无法扣减。当前库存: {material.stock}{material.unit}, "
                f"尝试扣减: {-delta}{material.unit}"
            )
        material.stock += delta
        self.session.flush()
        return material

    def delete(self, material_id: int) -> bool:
        """删除物料，检查是否有关联的已分配订单物料。"""
        material = self.get(material_id)
        if not material:
            return False
        active_count = self.session.scalar(
            select(func.count(OrderMaterial.id)).where(
                OrderMaterial.material_id == material_id,
                OrderMaterial.is_allocated == True,
            )
        )
        if active_count and active_count > 0:
            raise ValueError(
                f"物料「{material.name}」已被 {active_count} 个订单使用，无法删除"
            )
        self.session.delete(material)
        self.session.flush()
        return True