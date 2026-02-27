from typing import List, Optional
from uuid import UUID

from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.domain.models.orderItem.order_item import OrderItem
from app.domain.models.order.order import Order



class OrderItemRepository:

    def __init__(self, db: AsyncSession):

        self.db = db

    async def create(self, order_item: OrderItem) -> OrderItem:
        self.db.add(order_item)
        await self.db.commit()
        await self.db.refresh(order_item)
        return order_item

    async def get_all(self) -> List[OrderItem]:
        stmt = select(OrderItem).order_by(OrderItem.created_at)
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def get_by_id(self, item_id: UUID) -> Optional[OrderItem]:
        stmt = select(OrderItem).where(OrderItem.id == item_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_order_and_item_id(
        self,
        order_id: UUID,
        item_id: UUID
    ) -> Optional[OrderItem]:

        stmt = select(OrderItem).where(
            and_(
                OrderItem.order_id == order_id,
                OrderItem.id == item_id
            )
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_order(self, order_id: UUID) -> List[OrderItem]:
        stmt = (
            select(OrderItem)
            .where(OrderItem.order_id == order_id)
            .order_by(OrderItem.created_at)
        )
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def get_by_product(
        self,
        order_id: UUID,
        product_id: UUID
    ) -> Optional[OrderItem]:

        stmt = select(OrderItem).where(
            and_(
                OrderItem.order_id == order_id,
                OrderItem.product_id == product_id
            )
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()


    # async def update(self, order_item: OrderItem) -> OrderItem:
    #     await self.db.commit()
    #     await self.db.refresh(order_item)
    #     return order_item

    # async def bulk_update_status(
    #     self,
    #     item_ids: List[UUID],
    #     status: OrderItemStatus
    # ) -> int:

    #     stmt = (
    #         select(OrderItem)
    #         .where(OrderItem.id.in_(item_ids))
    #     )

    #     result = await self.db.execute(stmt)
    #     items = result.scalars().all()

    #     for item in items:
    #         item.status = status

    #     await self.db.commit()
    #     return len(items)


    async def delete(self, order_item: OrderItem) -> None:
        await self.db.delete(order_item)
        await self.db.commit()

    async def count_by_order(self, order_id: UUID) -> int:
        stmt = select(func.count(OrderItem.id)).where(
            OrderItem.order_id == order_id
        )
        return await self.db.scalar(stmt) or 0
    

    async def get_by_retailer(self, retailer_id):
        stmt = (
            select(OrderItem)
            .join(Order, OrderItem.order_id == Order.id)
            .where(Order.retailer_id == retailer_id)
            .options(
                selectinload(OrderItem.product),
                selectinload(OrderItem.order)   
            )
            .order_by(OrderItem.created_at.desc())
        )

        result = await self.db.execute(stmt)
        return result.scalars().all()

    # async def get_items_by_status(
    #     self,
    #     order_id: UUID,
    #     status: OrderItemStatus
    # ) -> List[OrderItem]:

    #     stmt = select(OrderItem).where(
    #         and_(
    #             OrderItem.order_id == order_id,
    #             OrderItem.status == status
    #         )
    #     )
    #     result = await self.db.execute(stmt)
    #     return result.scalars().all()

    async def exists(self, order_id: UUID, item_id: UUID) -> bool:
        stmt = select(OrderItem.id).where(
            and_(
                OrderItem.order_id == order_id,
                OrderItem.id == item_id
            )
        )
        result = await self.db.execute(stmt)
        return result.first() is not None

    async def product_exists_in_order(
        self,
        order_id: UUID,
        product_id: UUID
    ) -> bool:

        stmt = select(OrderItem.id).where(
            and_(
                OrderItem.order_id == order_id,
                OrderItem.product_id == product_id
            )
        )
        result = await self.db.execute(stmt)
        return result.first() is not None