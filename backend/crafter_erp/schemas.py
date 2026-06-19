"""Pydantic Schemas — 数据验证与序列化。

当前供 CLI 使用，后续 FastAPI 可直接复用这些 schema 作为请求/响应模型，
实现前后端接口的无缝对接。
"""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


# ──────────────────────────────────────────────
# Material
# ──────────────────────────────────────────────
class MaterialCreate(BaseModel):
    name: str = Field(..., max_length=100, description="物料名称")
    unit: str = Field("个", max_length=20, description="计量单位")
    stock: float = Field(0, ge=0, description="初始库存")
    low_stock_threshold: float = Field(0, ge=0, description="低库存预警阈值")
    unit_price: Optional[float] = Field(None, ge=0, description="物料单价")
    remark: Optional[str] = None


class MaterialUpdate(BaseModel):
    name: Optional[str] = None
    unit: Optional[str] = None
    stock: Optional[float] = Field(None, ge=0)
    low_stock_threshold: Optional[float] = Field(None, ge=0)
    unit_price: Optional[float] = Field(None, ge=0)
    remark: Optional[str] = None


class MaterialOut(BaseModel):
    id: int
    name: str
    unit: str
    stock: float
    low_stock_threshold: float
    unit_price: Optional[float]
    remark: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ──────────────────────────────────────────────
# Product
# ──────────────────────────────────────────────
class ProductCreate(BaseModel):
    name: str = Field(..., max_length=100, description="品类名称")
    description: Optional[str] = None
    default_steps: List[str] = Field(
        default_factory=list, description="默认步骤列表, 如 ['选料','设计','成品']"
    )


class ProductUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = None
    default_steps: Optional[List[str]] = None


class ProductOut(BaseModel):
    id: int
    name: str
    description: Optional[str]
    default_steps: List[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ProductMaterialLink(BaseModel):
    material_id: int
    material_name: str
    quantity_per_unit: float
    unit: str


class ProductDetail(ProductOut):
    """品类详情（含物料模板）"""
    materials: List[ProductMaterialLink] = []


# ──────────────────────────────────────────────
# Order
# ──────────────────────────────────────────────
class OrderCreate(BaseModel):
    order_number: str = Field(..., max_length=100, description="订单号")
    product_id: int
    customer_name: str = Field(..., max_length=100)
    customer_contact: Optional[str] = Field(None, max_length=200)
    quantity: int = Field(1, ge=1, le=99999)
    source: str = Field("手动录入", description="订单来源")
    due_date: Optional[datetime] = None
    selling_price: Optional[float] = Field(None, ge=0, description="售价")
    notes: Optional[str] = None


class OrderOut(BaseModel):
    id: int
    order_number: str
    product_id: int
    product_name: str
    customer_name: str
    customer_contact: Optional[str]
    quantity: int
    status: str
    source: str
    due_date: Optional[datetime]
    selling_price: Optional[float]
    notes: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class OrderStepOut(BaseModel):
    id: int
    step_index: int
    name: str
    status: str
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    notes: Optional[str]


class OrderMaterialOut(BaseModel):
    id: int
    material_id: int
    material_name: str
    unit: str
    quantity_needed: float
    is_allocated: bool


class OrderDetail(OrderOut):
    """订单详情（含步骤 + 物料）"""
    steps: List[OrderStepOut] = []
    materials: List[OrderMaterialOut] = []


# ──────────────────────────────────────────────
# Step
# ──────────────────────────────────────────────
class StepAdvanceResult(BaseModel):
    """步骤推进结果"""
    order_id: int
    order_number: str
    completed_step: Optional[str] = None
    next_step: Optional[str] = None
    order_status: str
    message: str


class PendingStepOut(BaseModel):
    """待处理步骤提醒"""
    order_id: int
    order_number: str
    product_name: str
    customer_name: str
    step_index: int
    step_name: str
    step_status: str
