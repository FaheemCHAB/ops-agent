from fastapi import APIRouter, Depends, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional,List,Union
from uuid import UUID

from app.core.database import get_db
from app.dependencies.auth import get_current_user
from app.domain.order.order_service import OrderService
from app.domain.order.order_schema import (
    OrderCreate, OrderUpdate, OrderStatusUpdate,
    OrderResponse, PaginatedOrderResponse,RetailerOrderResponse
)
from app.domain.models.enums.order_status import OrderStatus

from app.dependencies.roles import (
    supplier_only,
    supplier_or_retailer
)

router = APIRouter(prefix="/orders", tags=["Orders"])


@router.post("/", response_model=Union[RetailerOrderResponse,OrderResponse], status_code=status.HTTP_201_CREATED)
async def create_order(
    order_data: OrderCreate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    service = OrderService(db)
    order = await service.create_order(order_data, current_user)
     # Retailer specific response
    if current_user.role == "RETAILER":
        return RetailerOrderResponse.from_orm(order)
    else:
        return OrderResponse.from_orm(order)


@router.get("/", response_model=PaginatedOrderResponse,
    dependencies=[Depends(supplier_only)]
    )
async def list_orders(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    status: Optional[OrderStatus] = Query(None, description="Filter by order status"),
    db: AsyncSession = Depends(get_db),
):
    """
    List orders with filtering and pagination
    
    - Retailers see their own orders
    - Admins see all orders
    """
    service = OrderService(db)
    return await service.list_orders(
        page=page,
        page_size=page_size,
        status=status,
    )


@router.get("/{order_id}", response_model=OrderResponse)
async def get_order(
    order_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """
    Get order details by ID
    
    Includes all order items and full order information
    """
    service = OrderService(db)
    order = await service.get_order_by_id(order_id, current_user)
    return OrderResponse.from_orm(order)


@router.patch("/{order_id}", response_model=OrderResponse)
async def update_order(
    order_id: UUID,
    order_update: OrderUpdate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """
    Update order fields
    
    - Retailers can only update PENDING orders
    - Admins have full access
    """
    service = OrderService(db)
    order = await service.update_order(order_id, order_update, current_user)
    return OrderResponse.from_orm(order)


@router.patch("/{order_id}/status", response_model=OrderResponse)
async def update_order_status(
    order_id: UUID,
    status_update: OrderStatusUpdate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """
    Update order status
    
    Validates status transitions:
    - PENDING -> ACCEPTED -> PROCESSING -> SHIPPED -> DELIVERED -> COMPLETED
    - CANCELLED can be set from PENDING or ACCEPTED
    """
    service = OrderService(db)
    order = await service.update_order_status(order_id, status_update, current_user)
    return OrderResponse.from_orm(order)


@router.delete("/{order_id}/cancel", status_code=status.HTTP_204_NO_CONTENT)
async def cancel_order(
    order_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """
    Cancel an order
    
    - Only retailers can cancel their own orders
    - Can only cancel PENDING or ACCEPTED orders
    """
    service = OrderService(db)
    await service.cancel_order(order_id, current_user)

# @router.get("/retailer/{retailer_id}", response_model=List[RetailerOrderResponse])
# async def get_orders_by_retailer(
#     retailer_id: UUID,
#     db: AsyncSession = Depends(get_db),
#     current_user = Depends(get_current_user)
# ):
#     service = OrderService(db)
#     return await service.get_orders_by_retailer_id(retailer_id, current_user)
