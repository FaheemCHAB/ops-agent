from typing import List, Optional, Tuple, Dict
from uuid import UUID

from sqlalchemy import select, func, and_, or_
from sqlalchemy.orm import joinedload
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models.order.order import Order
from app.domain.models.enums.order_status import OrderStatus


class OrderRepository:
    """Repository for Order data access (ASYNC)"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, order: Order) -> Order:
        self.db.add(order)
        await self.db.commit()
        await self.db.refresh(order, ["items", "retailer"])  #  Eagerly load items
        return order

    async def get_by_id(self, order_id: UUID, include_items: bool = True) -> Optional[Order]:
        stmt = select(Order).where(Order.id == order_id)
        if include_items:
            stmt = stmt.options(joinedload(Order.items))
        stmt = stmt.options(joinedload(Order.retailer))
        result = await self.db.execute(stmt)
        return result.unique().scalar_one_or_none()

    async def get_all(
        self,
        page: int = 1,
        page_size: int = 20,
        status: Optional[OrderStatus] = None,
    ) -> Tuple[List[Order], int]:
        
        #         retailer_id: Optional[UUID] = None,
        # supplier_id: Optional[UUID] = None,
        # user_id: Optional[UUID] = None,
        # is_admin: bool = False

        stmt = select(Order)

    # Filters
        if status:
            stmt = stmt.where(Order.status == status)

    # Total count
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = await self.db.scalar(count_stmt)

    # ✅ ADD EAGER LOADING HERE
        stmt =  stmt.options(joinedload(Order.items), joinedload(Order.retailer))
    
    # Pagination
        stmt = (
            stmt.order_by(Order.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )

        result = await self.db.execute(stmt)
    # ✅ Use unique() when using joinedload
        orders = result.unique().scalars().all()

        return orders, total or 0


    async def update(self, order: Order) -> Order:
        await self.db.commit()
        await self.db.refresh(order)
        return order


    async def delete(self, order: Order) -> None:
        await self.db.delete(order)
        await self.db.commit()


    async def get_by_retailer(self, retailer_id: UUID) -> List[Order]:
        stmt = (
            select(Order)
            .where(Order.retailer_id == retailer_id)
            .order_by(Order.created_at.desc())
        )
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def get_by_supplier(self, supplier_id: UUID) -> List[Order]:
        stmt = (
            select(Order)
            .where(Order.supplier_id == supplier_id)
            .order_by(Order.created_at.desc())
        )
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def get_pending_orders(
        self,
        supplier_id: Optional[UUID] = None
    ) -> List[Order]:

        stmt = select(Order).where(Order.status == OrderStatus.PENDING)

        if supplier_id:
            stmt = stmt.where(Order.supplier_id == supplier_id)

        stmt = stmt.order_by(Order.created_at.desc())

        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def count_by_status(
        self,
        user_id: UUID,
        is_retailer: bool = True
    ) -> Dict[OrderStatus, int]:

        filter_field = (
            Order.retailer_id if is_retailer else Order.supplier_id
        )

        stmt = (
            select(Order.status, func.count(Order.id))
            .where(filter_field == user_id)
            .group_by(Order.status)
        )

        result = await self.db.execute(stmt)
        rows = result.all()

        return {status: count for status, count in rows}

    async def get_total_value(
        self,
        user_id: UUID,
        is_retailer: bool = True
    ) -> float:

        filter_field = (
            Order.retailer_id if is_retailer else Order.supplier_id
        )

        stmt = select(func.sum(Order.total_amount)).where(
            filter_field == user_id
        )

        result = await self.db.scalar(stmt)
        return float(result) if result else 0.0

    async def exists(self, order_id: UUID) -> bool:
        stmt = select(Order.id).where(Order.id == order_id)
        result = await self.db.execute(stmt)
        return result.first() is not None

    async def can_user_access(
        self,
        order_id: UUID,
        user_id: UUID
    ) -> bool:

        stmt = select(Order.id).where(
            and_(
                Order.id == order_id,
                or_(
                    Order.retailer_id == user_id,
                    Order.supplier_id == user_id
                )
            )
        )

        result = await self.db.execute(stmt)
        return result.first() is not None
    
    async def get_by_retailer(self, retailer_id: UUID) -> List[Order]:
        stmt = select(Order).where(Order.retailer_id == retailer_id).options(
            joinedload(Order.items), joinedload(Order.retailer)
        ).order_by(Order.created_at.desc())
        result = await self.db.execute(stmt)
        return result.unique().scalars().all()

