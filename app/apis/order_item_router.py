from fastapi import APIRouter, Depends, status, Query
from sqlalchemy.ext.asyncio import AsyncSession  # ✅ Change this
from typing import Optional, List
from uuid import UUID

from app.core.database import get_db
from app.domain.orderItem.order_item_service import OrderItemService
from app.domain.orderItem.order_item_schema import (
    OrderItemCreate, OrderItemUpdate, OrderItemResponse,RetailerOrderItemResponse
)
from app.dependencies.auth import get_current_user

from app.dependencies.roles import (
    supplier_only,
    supplier_or_retailer
)

router = APIRouter(prefix="/order_items", tags=["Order Items"])

@router.get("/", response_model=List[RetailerOrderItemResponse], dependencies=[Depends(supplier_or_retailer)])
async def get_all_order_items(
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """
    Get all order items specific to a retailer
    """
    service = OrderItemService(db)
    items = await service.get_all(current_user)
    return [OrderItemResponse.from_orm(item) for item in items]


@router.post("/{order_id}/items", response_model=OrderItemResponse, status_code=status.HTTP_201_CREATED)
async def add_item_to_order(  # ✅ Add async
    order_id: UUID,
    item_data: OrderItemCreate,
    db: AsyncSession = Depends(get_db),  # ✅ AsyncSession
):
    """
    Add a single item to an order
    
    - Only retailers can add items
    - Can only add to PENDING orders
    - Product must not already exist in order
    """
    service = OrderItemService(db)
    item = await service.add_item_to_order(order_id, item_data, current_user=None)  # ✅ Add await
    return OrderItemResponse.from_orm(item)


# @router.get("/{order_id}/items", response_model=List[OrderItemResponse])
# async def get_order_items(  # ✅ Add async
#     order_id: UUID,
#     db: AsyncSession = Depends(get_db),  # ✅ AsyncSession
# ):
#     """
#     Get all items for an order
#     """
#     service = OrderItemService(db)
#     items = await service.get_items_by_order(order_id)  # ✅ Add await
#     return [OrderItemResponse.from_orm(item) for item in items]


# @router.get("/{order_id}/items/{item_id}", response_model=OrderItemResponse)
# async def get_order_item(  # ✅ Add async
#     order_id: UUID,
#     item_id: UUID,
#     db: AsyncSession = Depends(get_db),  # ✅ AsyncSession
# ):
#     """
#     Get a specific order item
#     """
#     service = OrderItemService(db)
#     item = await service.get_item(order_id, item_id, current_user=None)  # ✅ Add await
#     return OrderItemResponse.from_orm(item)


@router.patch("/{order_id}/items/{item_id}", response_model=OrderItemResponse)
async def update_order_item(  # ✅ Add async
    order_id: UUID,
    item_id: UUID,
    item_update: OrderItemUpdate,
    db: AsyncSession = Depends(get_db),  # ✅ AsyncSession
):
    """
    Update an order item
    
    - Retailers can update quantity/price for PENDING orders
    - Suppliers can update item status
    - Admins have full access
    """
    service = OrderItemService(db)
    item = await service.update_item(order_id, item_id, item_update, current_user=None)  # ✅ Add await
    return OrderItemResponse.from_orm(item)


@router.delete("/{order_id}/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_order_item(  # ✅ Add async
    order_id: UUID,
    item_id: UUID,
    db: AsyncSession = Depends(get_db),  # ✅ AsyncSession
):
    """
    Remove an item from an order
    
    - Only retailers can remove items
    - Can only remove from PENDING orders
    - Cannot remove the last item (order must have at least one item)
    """
    service = OrderItemService(db)
    await service.remove_item(order_id, item_id, current_user=None)  # ✅ Add await