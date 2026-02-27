from fastapi import HTTPException, status
from typing import List
from uuid import UUID
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select,func


from app.domain.models.orderItem.order_item import OrderItem
from app.domain.order.order_repository import OrderRepository
from app.domain.orderItem.order_item_repository import OrderItemRepository
from app.domain.models.order.order import Order
from app.domain.models.product.product import Product
from app.domain.models.stock.stock import Stock
from app.domain.orderItem.order_item_schema import OrderItemCreate, OrderItemUpdate
from app.domain.models.enums.order_status import OrderStatus


class OrderItemService:
    """Service layer for order item operations"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.order_repo = OrderRepository(db)
        self.item_repo = OrderItemRepository(db)

    async def get_all(self, current_user):
        return await self.item_repo.get_by_retailer(current_user.id)
       
        
    async def add_item_to_order(
        self,
        order_id: UUID,
        item_data: OrderItemCreate,
        current_user
    ) -> OrderItem:
        """Add item to order (no pricing)"""
        order = await self._get_order_with_auth(order_id)
        
        if order.status != OrderStatus.PENDING:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot add items to {order.status} order"
            )
        
        if await self.item_repo.product_exists_in_order(order_id, item_data.product_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Product already exists in order"
            )
        
        # Get product
        stmt = select(Product).where(Product.id == item_data.product_id)
        result = await self.db.execute(stmt)
        product = result.scalar_one_or_none()
        
        if not product:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Product {item_data.product_id} not found"
            )
        
        # Get stock for this product
        stock_stmt = select(Stock).where(Stock.product_id == product.id)
        stock_result = await self.db.execute(stock_stmt)
        stock = stock_result.scalar_one_or_none()

        # Determine available quantity
        available_quantity = stock.stock_quantity if stock else 0
                    
        # Create order item (no pricing)
        order_item = OrderItem(
            order_id=order_id,
            product_id=item_data.product_id,
            product_name=product.name,
            product_sku=getattr(product, 'sku', None),
            requested_quantity=item_data.quantity,  # Changed from 'quantity'
            available_quantity=available_quantity
        )
        
        order_item = await self.item_repo.create(order_item)
        
        # Update order timestamp
        order.updated_at = datetime.utcnow()
        await self.order_repo.update(order)
        
        return order_item
    
    async def get_items_by_order(self, order_id: UUID) -> List[OrderItem]:
        """Get all items for order"""
        return await self.item_repo.get_by_order(order_id)

    async def get_item(self, order_id: UUID, item_id: UUID, current_user) -> OrderItem:
        """Get specific item"""
        await self._get_order_with_auth(order_id)
        
        item = await self.item_repo.get_by_order_and_item_id(order_id, item_id)
        if not item:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Item {item_id} not found"
            )
        return item

    async def update_item(
        self,
        order_id: UUID,
        item_id: UUID,
        item_update: OrderItemUpdate,
        current_user
    ) -> OrderItem:
        """Update order item quantity"""
        order = await self._get_order_with_auth(order_id)
        
        item = await self.item_repo.get_by_order_and_item_id(order_id, item_id)
        if not item:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Item {item_id} not found"
            )
        
        is_retailer = str(order.retailer_id) == str(current_user.id)
        is_admin = self._is_admin(current_user)
        
        # Only allow quantity updates (no price updates)
        if item_update.quantity is not None:
            if not (is_retailer or is_admin):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Only retailer can update quantity"
                )
            
            if order.status != OrderStatus.PENDING:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Cannot update items for {order.status} order"
                )
            
            item.requested_quantity = item_update.quantity  # Changed from 'quantity'
        
        # Update timestamps
        item.updated_at = datetime.utcnow()
        order.updated_at = datetime.utcnow()
        
        item = await self.item_repo.update(item)
        await self.order_repo.update(order)
        
        return item

    async def remove_item(self, order_id: UUID, item_id: UUID, current_user):
        """Remove item from order"""
        order = await self._get_order_with_auth(order_id)
        
        if str(order.retailer_id) != str(current_user.id) and not self._is_admin(current_user):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only retailer can remove items"
            )
        
        if order.status != OrderStatus.PENDING:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot remove items from {order.status} order"
            )
        
        item_count = await self.item_repo.count_by_order(order_id)
        if item_count <= 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot remove last item. Delete the order instead."
            )
        
        item = await self.item_repo.get_by_order_and_item_id(order_id, item_id)
        if not item:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Item {item_id} not found"
            )
        
        await self.item_repo.delete(item)
        
        # Update order timestamp
        order.updated_at = datetime.utcnow()
        await self.order_repo.update(order)

    async def bulk_add_items(
        self,
        order_id: UUID,
        items_data: List[OrderItemCreate],
        current_user
    ) -> List[OrderItem]:
        """Bulk add items (no pricing)"""
        order = await self._get_order_with_auth(order_id)
        
        if str(order.retailer_id) != str(current_user.id) and not self._is_admin(current_user):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only retailer can add items"
            )
        
        if order.status != OrderStatus.PENDING:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot add items to {order.status} order"
            )
        
        new_items = []
        for item_data in items_data:
            if await self.item_repo.product_exists_in_order(order_id, item_data.product_id):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Product {item_data.product_id} already in order"
                )
            
            # Get product
            stmt = select(Product).where(Product.id == item_data.product_id)
            result = await self.db.execute(stmt)
            product = result.scalar_one_or_none()
            
            if not product:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Product {item_data.product_id} not found"
                )
            # Get stock
            stock_stmt = select(Stock).where(Stock.product_id == product.id)
            stock_result = await self.db.execute(stock_stmt)
            stock = stock_result.scalar_one_or_none()

            available_quantity = stock.stock_quantity if stock else 0
            
            # Create order item (no pricing)
            order_item = OrderItem(
                order_id=order_id,
                product_id=item_data.product_id,
                product_name=product.name,
                product_sku=getattr(product, 'sku', None),
                available_quantity=available_quantity,
                requested_quantity=item_data.quantity  # Changed from 'quantity'
            )
            new_items.append(await self.item_repo.create(order_item))
        
        # Update order timestamp
        order.updated_at = datetime.utcnow()
        await self.order_repo.update(order)
        
        return new_items

    # Helper methods
    async def _get_order_with_auth(self, order_id: UUID) -> Order:
        """Get order with auth check"""
        order = await self.order_repo.get_by_id(order_id, include_items=True)
        
        if not order:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Order {order_id} not found"
            )
        
        return order

    def _is_admin(self, user) -> bool:
        """Check if user is admin"""
        return getattr(user, 'role', None) == 'ADMIN'