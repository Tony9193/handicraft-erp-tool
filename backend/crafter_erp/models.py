"""ORM 数据模型。

核心实体关系：

  Product(手工艺品品类) ──┬── ProductMaterial(品类所需物料模板)
                         │
  Order(订单) ───────────┼── OrderStep(制作步骤节点)
                         │
                         └── OrderMaterial(订单实际物料)

  Material(物料库存)

业务流程：
1. 创建 Product 品类，设定默认步骤 + 所需物料模板
2. 录入 / 导入 Order 订单时，自动根据 Product 模板：
   - 生成 OrderStep 步骤节点
   - 匹配生成 OrderMaterial 物料清单
3. 创作者逐步确认 OrderStep，系统跟踪进度并提醒待处理步骤
"""

from datetime import datetime
from typing import List, Optional

from sqlalchemy import Float, ForeignKey, Integer, String, Text, DateTime, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def _now() -> datetime:
    """返回当前本地时间（naive datetime，兼容 SQLite）。"""
    return datetime.now()


class TimestampMixin:
    """自动维护 created_at / updated_at"""
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=_now, onupdate=_now
    )


# ──────────────────────────────────────────────
# 物料库存
# ──────────────────────────────────────────────
class Material(Base, TimestampMixin):
    """物料库存表 — 手工艺品制作所需的各类原材料。"""
    __tablename__ = "materials"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, comment="物料名称")
    unit: Mapped[str] = mapped_column(String(20), nullable=False, default="个", comment="计量单位")
    stock: Mapped[float] = mapped_column(Float, default=0, comment="当前库存")
    low_stock_threshold: Mapped[float] = mapped_column(
        Float, default=0, comment="低库存预警阈值"
    )
    unit_price: Mapped[Optional[float]] = mapped_column(
        Float, nullable=True, comment="物料单价"
    )
    remark: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="备注")

    # 关联
    product_links: Mapped[List["ProductMaterial"]] = relationship(
        back_populates="material", cascade="all, delete-orphan"
    )
    order_links: Mapped[List["OrderMaterial"]] = relationship(
        back_populates="material", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Material {self.name} 库存={self.stock}{self.unit}>"


# ──────────────────────────────────────────────
# 手工艺品品类（模板）
# ──────────────────────────────────────────────
class Product(Base, TimestampMixin):
    """手工艺品品类表 — 如陶瓷杯、皮革卡包、手捏花瓶等。

    每个品类预设：
    - default_steps: 默认制作步骤（JSON 字符串，如 ["选料","设计","切割开料"]）
    - 关联 ProductMaterial: 该品类单件所需物料模板
    """
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, comment="品类名称")
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="品类描述")
    default_steps: Mapped[str] = mapped_column(
        Text, default="[]", comment='默认步骤 JSON, 如 ["选料","设计","成品"]'
    )

    # 关联
    material_links: Mapped[List["ProductMaterial"]] = relationship(
        back_populates="product", cascade="all, delete-orphan"
    )
    orders: Mapped[List["Order"]] = relationship(back_populates="product")

    def __repr__(self) -> str:
        return f"<Product {self.name}>"


class ProductMaterial(Base):
    """品类-物料关联表 — 定义某品类单件所需物料及用量。"""
    __tablename__ = "product_materials"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), nullable=False)
    material_id: Mapped[int] = mapped_column(ForeignKey("materials.id"), nullable=False)
    quantity_per_unit: Mapped[float] = mapped_column(
        Float, default=1, comment="单件用量"
    )

    product: Mapped["Product"] = relationship(back_populates="material_links")
    material: Mapped["Material"] = relationship(back_populates="product_links")

    def __repr__(self) -> str:
        return f"<ProductMaterial product={self.product_id} material={self.material_id} qty={self.quantity_per_unit}>"


# ──────────────────────────────────────────────
# 订单
# ──────────────────────────────────────────────
class Order(Base, TimestampMixin):
    """订单表 — 可从电商平台导入或手动录入。"""
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_number: Mapped[str] = mapped_column(
        String(100), nullable=False, unique=True, comment="订单号（电商平台或自动生成）"
    )
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), nullable=False)
    customer_name: Mapped[str] = mapped_column(String(100), nullable=False, comment="客户姓名")
    customer_contact: Mapped[Optional[str]] = mapped_column(
        String(200), nullable=True, comment="客户联系方式"
    )
    quantity: Mapped[int] = mapped_column(Integer, default=1, comment="订购数量")
    status: Mapped[str] = mapped_column(
        String(20), default="pending", comment="订单状态: pending/in_progress/completed/shipped/cancelled"
    )
    source: Mapped[str] = mapped_column(
        String(50), default="手动录入", comment="订单来源平台"
    )
    due_date: Mapped[Optional[datetime]] = mapped_column(
        DateTime, nullable=True, comment="截止日期"
    )
    selling_price: Mapped[Optional[float]] = mapped_column(
        Float, nullable=True, comment="售价"
    )
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="订单备注")

    # 关联
    product: Mapped["Product"] = relationship(back_populates="orders")
    steps: Mapped[List["OrderStep"]] = relationship(
        back_populates="order", cascade="all, delete-orphan", order_by="OrderStep.step_index"
    )
    materials: Mapped[List["OrderMaterial"]] = relationship(
        back_populates="order", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Order {self.order_number} [{self.status}]>"


class OrderStep(Base, TimestampMixin):
    """订单制作步骤节点表 — 每个订单拆解为多个步骤。"""
    __tablename__ = "order_steps"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), nullable=False)
    step_index: Mapped[int] = mapped_column(Integer, nullable=False, comment="步骤序号(1-based)")
    name: Mapped[str] = mapped_column(String(100), nullable=False, comment="步骤名称")
    status: Mapped[str] = mapped_column(
        String(20), default="pending", comment="步骤状态: pending/in_progress/completed/skipped"
    )
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="步骤备注")

    order: Mapped["Order"] = relationship(back_populates="steps")

    def __repr__(self) -> str:
        return f"<OrderStep #{self.step_index} {self.name} [{self.status}]>"


class OrderMaterial(Base, TimestampMixin):
    """订单物料清单表 — 根据品类模板自动匹配生成。"""
    __tablename__ = "order_materials"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), nullable=False)
    material_id: Mapped[int] = mapped_column(ForeignKey("materials.id"), nullable=False)
    quantity_needed: Mapped[float] = mapped_column(Float, nullable=False, comment="所需总量")
    is_allocated: Mapped[bool] = mapped_column(
        Boolean, default=False, comment="是否已从库存分配"
    )

    order: Mapped["Order"] = relationship(back_populates="materials")
    material: Mapped["Material"] = relationship(back_populates="order_links")

    def __repr__(self) -> str:
        return f"<OrderMaterial order={self.order_id} material={self.material_id} needed={self.quantity_needed}>"
