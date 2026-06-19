"""订单服务 — 核心业务逻辑。

创建订单时自动：
1. 根据品类默认步骤生成 OrderStep 节点
2. 根据品类物料模板匹配生成 OrderMaterial 清单
3. 检查库存并自动扣减
"""

import csv
import io
import json
import uuid
from datetime import datetime, timezone
from typing import List, Optional, Tuple

from sqlalchemy import func, select, or_
from sqlalchemy.orm import Session, joinedload

from ..config import VALID_TRANSITIONS
from ..models import Order, OrderStep, OrderMaterial, Product, ProductMaterial, Material
from ..schemas import OrderCreate
from .product_service import ProductService


class OrderService:
    """订单全生命周期管理。"""

    def __init__(self, session: Session):
        self.session = session
        self.product_svc = ProductService(session)

    def _check_and_allocate_materials(self, order: Order) -> List[str]:
        """检查库存是否充足，充足则扣减并标记已分配。返回低库存警告列表。"""
        warnings = []
        for om in order.materials:
            material = self.session.get(Material, om.material_id)
            if not material:
                raise ValueError(f"物料不存在: id={om.material_id}")
            if material.stock < om.quantity_needed:
                raise ValueError(
                    f"物料「{material.name}」库存不足: "
                    f"需要 {om.quantity_needed}{material.unit}, "
                    f"当前库存 {material.stock}{material.unit}"
                )
            material.stock -= om.quantity_needed
            om.is_allocated = True
            if material.stock <= material.low_stock_threshold:
                warnings.append(
                    f"物料「{material.name}」库存已低于预警阈值 "
                    f"({material.stock}{material.unit}/{material.low_stock_threshold}{material.unit})"
                )
        return warnings

    def create(self, data: OrderCreate) -> dict:
        """创建订单，自动生成步骤节点 + 物料清单 + 库存扣减。"""
        product = self.product_svc.get(data.product_id)
        if not product:
            raise ValueError(f"品类不存在: id={data.product_id}")

        # 检查订单号唯一性
        existing = self.session.scalar(
            select(Order).where(Order.order_number == data.order_number)
        )
        if existing:
            raise ValueError(f"订单号已存在: {data.order_number}")

        order = Order(
            order_number=data.order_number,
            product_id=data.product_id,
            customer_name=data.customer_name,
            customer_contact=data.customer_contact,
            quantity=data.quantity,
            status="pending",
            source=data.source,
            due_date=data.due_date,
            selling_price=data.selling_price,
            notes=data.notes,
        )
        self.session.add(order)
        self.session.flush()

        # ── 自动生成步骤节点 ──
        default_steps = self.product_svc.get_default_steps(product)
        for idx, step_name in enumerate(default_steps, start=1):
            step = OrderStep(
                order_id=order.id,
                step_index=idx,
                name=step_name,
                status="pending",
            )
            self.session.add(step)

        # ── 自动匹配物料清单 + 库存扣减 ──
        product_materials = self.product_svc.get_materials(product.id)
        for pm in product_materials:
            om = OrderMaterial(
                order_id=order.id,
                material_id=pm.material_id,
                quantity_needed=pm.quantity_per_unit * order.quantity,
                is_allocated=False,
            )
            self.session.add(om)

        # 库存检查与扣减
        warnings = self._check_and_allocate_materials(order)

        return {
            "order": order,
            "warnings": warnings,
        }

    def import_csv(self, csv_text: str) -> dict:
        """解析 CSV 文本并批量创建订单。

        返回格式:
        {
            "success_count": int,
            "failed_count": int,
            "warnings": List[str],
            "failures": [{"row": int, "reason": str}, ...]
        }
        """
        reader = csv.DictReader(io.StringIO(csv_text))
        if not reader.fieldnames:
            return {
                "success_count": 0,
                "failed_count": 0,
                "warnings": ["CSV 为空或没有标题行"],
                "failures": [],
            }

        seen_order_numbers: set = set()
        warnings: List[str] = []
        failures: List[dict] = []
        success_count = 0

        for row_idx, raw_row in enumerate(reader, start=2):
            row = {
                key.lower().strip(): (value.strip() if value is not None else "")
                for key, value in raw_row.items()
            }

            try:
                # 订单号处理
                order_number = row.get("order_number", "").strip()
                if order_number:
                    if order_number in seen_order_numbers:
                        failures.append(
                            {"row": row_idx, "reason": f"CSV 内订单号重复: {order_number}"}
                        )
                        continue
                    existing = self.session.scalar(
                        select(Order).where(Order.order_number == order_number)
                    )
                    if existing:
                        failures.append(
                            {"row": row_idx, "reason": f"订单号已存在: {order_number}"}
                        )
                        continue
                else:
                    order_number = (
                        f"CSV-{datetime.now().strftime('%Y%m%d%H%M%S')}"
                        f"-{uuid.uuid4().hex[:4].upper()}"
                    )
                seen_order_numbers.add(order_number)

                # 品类匹配
                product_id_str = row.get("product_id", "").strip()
                product_name = row.get("product_name", "").strip()
                if product_id_str:
                    try:
                        product_id = int(product_id_str)
                    except ValueError:
                        failures.append(
                            {"row": row_idx, "reason": f"product_id 格式无效: {product_id_str}"}
                        )
                        continue
                    product = self.session.get(Product, product_id)
                    if not product:
                        failures.append(
                            {"row": row_idx, "reason": f"品类不存在: id={product_id}"}
                        )
                        continue
                elif product_name:
                    product = self.session.scalar(
                        select(Product).where(
                            func.lower(Product.name) == product_name.lower()
                        )
                    )
                    if not product:
                        product = self.session.scalar(
                            select(Product).where(
                                func.lower(Product.name).like(f"%{product_name.lower()}%")
                            )
                        )
                    if not product:
                        failures.append(
                            {"row": row_idx, "reason": f"品类不存在: {product_name}"}
                        )
                        continue
                    product_id = product.id
                else:
                    failures.append(
                        {"row": row_idx, "reason": "product_id 与 product_name 至少提供一个"}
                    )
                    continue

                # 客户名称
                customer_name = row.get("customer_name", "").strip()
                if not customer_name:
                    failures.append(
                        {"row": row_idx, "reason": "customer_name 不能为空"}
                    )
                    continue

                # 数量
                quantity_str = row.get("quantity", "").strip()
                if quantity_str:
                    try:
                        quantity = int(quantity_str)
                    except ValueError:
                        failures.append(
                            {"row": row_idx, "reason": f"quantity 格式无效: {quantity_str}"}
                        )
                        continue
                else:
                    quantity = 1

                # 来源
                source = row.get("source", "").strip() or "CSV导入"

                # 截止日期
                due_date = None
                due_date_str = row.get("due_date", "").strip()
                if due_date_str:
                    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
                        try:
                            due_date = datetime.strptime(due_date_str, fmt)
                            break
                        except ValueError:
                            continue
                    else:
                        failures.append(
                            {"row": row_idx, "reason": f"due_date 格式无效: {due_date_str}"}
                        )
                        continue

                # 售价
                selling_price = None
                selling_price_str = row.get("selling_price", "").strip()
                if selling_price_str:
                    try:
                        selling_price = float(selling_price_str)
                    except ValueError:
                        failures.append(
                            {"row": row_idx, "reason": f"selling_price 格式无效: {selling_price_str}"}
                        )
                        continue

                # 联系方式 / 备注
                customer_contact = row.get("customer_contact", "").strip() or None
                notes = row.get("notes", "").strip() or None

                order_create = OrderCreate(
                    order_number=order_number,
                    product_id=product_id,
                    customer_name=customer_name,
                    customer_contact=customer_contact,
                    quantity=quantity,
                    source=source,
                    due_date=due_date,
                    selling_price=selling_price,
                    notes=notes,
                )

                # 每行使用 savepoint，失败只回滚当前行
                with self.session.begin_nested():
                    create_result = self.create(order_create)
                    success_count += 1
                    warnings.extend(create_result.get("warnings", []))

            except ValueError as e:
                failures.append({"row": row_idx, "reason": str(e)})
                continue
            except Exception as e:
                failures.append({"row": row_idx, "reason": f"未知错误: {str(e)}"})
                continue

        # 警告去重并保持顺序
        warnings = list(dict.fromkeys(warnings))

        return {
            "success_count": success_count,
            "failed_count": len(failures),
            "warnings": warnings,
            "failures": failures,
        }

    def get(self, order_id: int) -> Optional[Order]:
        return self.session.get(Order, order_id)

    def get_by_number(self, order_number: str) -> Optional[Order]:
        return self.session.scalar(
            select(Order).where(Order.order_number == order_number)
        )

    def list_all(
        self,
        status: Optional[str] = None,
        product_id: Optional[int] = None,
        search: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> Tuple[List[Order], int]:
        """分页查询订单，支持搜索和筛选。"""
        stmt = select(Order).options(joinedload(Order.product))
        count_stmt = select(func.count(Order.id))

        if status:
            stmt = stmt.where(Order.status == status)
            count_stmt = count_stmt.where(Order.status == status)
        if product_id:
            stmt = stmt.where(Order.product_id == product_id)
            count_stmt = count_stmt.where(Order.product_id == product_id)
        if search:
            search_filter = or_(
                Order.order_number.contains(search),
                Order.customer_name.contains(search),
            )
            stmt = stmt.where(search_filter)
            count_stmt = count_stmt.where(search_filter)

        total = self.session.scalar(count_stmt) or 0
        orders = list(
            self.session.scalars(
                stmt.order_by(Order.created_at.desc())
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
        )
        return orders, total

    def update_status(self, order_id: int, status: str) -> Optional[Order]:
        """更新订单状态（带状态机校验）。"""
        order = self.get(order_id)
        if not order:
            return None
        allowed = VALID_TRANSITIONS.get(order.status, set())
        if status not in allowed:
            raise ValueError(
                f"不允许从「{order.status}」直接变更为「{status}」。"
                f"允许的变更: {allowed}"
            )
        if status == "cancelled":
            for om in order.materials:
                if om.is_allocated:
                    material = self.session.get(Material, om.material_id)
                    if material:
                        material.stock += om.quantity_needed
                        om.is_allocated = False
        order.status = status
        self.session.flush()
        return order

    def delete(self, order_id: int) -> bool:
        """删除订单，回退已分配的物料库存。"""
        order = self.get(order_id)
        if not order:
            return False
        for om in order.materials:
            if om.is_allocated:
                material = self.session.get(Material, om.material_id)
                if material:
                    material.stock += om.quantity_needed
        self.session.delete(order)
        self.session.flush()
        return True

    def get_detail(self, order_id: int) -> Optional[dict]:
        """获取订单完整详情（含步骤 + 物料），返回字典便于展示。"""
        order = self.get(order_id)
        if not order:
            return None

        steps = list(
            self.session.scalars(
                select(OrderStep)
                .where(OrderStep.order_id == order_id)
                .order_by(OrderStep.step_index)
            )
        )
        materials = list(
            self.session.scalars(
                select(OrderMaterial).where(OrderMaterial.order_id == order_id)
            )
        )

        return {
            "order": order,
            "product": order.product,
            "steps": steps,
            "materials": materials,
        }
