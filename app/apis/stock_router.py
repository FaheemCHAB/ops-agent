from fastapi import APIRouter, Depends, Query, status
from typing import List, Optional
from uuid import UUID

from app.domain.stock.stock_service import StockService
from app.domain.stock.stock_schema import (
    StockCreate,
    StockQuantityAdjust,
    StockResponse
)
from app.apis.dependencies import get_stock_service
from app.dependencies.roles import (
    supplier_only)

router = APIRouter(prefix="/stocks", tags=["Stocks"])


# -------------------------
# SUPPLIER ONLY
# -------------------------

@router.post(
    "/",
    response_model=StockResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(supplier_only)]
)
async def create_stock(
    data: StockCreate,
    service: StockService = Depends(get_stock_service)
):
    """Create new stock"""
    return await service.create_stock(data)


@router.put(
    "/{stock_id}",
    dependencies=[Depends(supplier_only)]
)
async def update_stock(
    stock_id: UUID,
    data:StockQuantityAdjust,
    service: StockService = Depends(get_stock_service)
):
    """Update stock"""
    return await service.adjust_stock_quantity(
        stock_id, 
        data.operation, 
        data.quantity
    )


@router.delete(
    "/{stock_id}",
    dependencies=[Depends(supplier_only)]
)
async def delete_stock(
    stock_id: UUID,
    service: StockService = Depends(get_stock_service)
):
    """Delete stock"""
    return await service.delete_stock(stock_id)



@router.get(
    "/{stock_id}",
    response_model=StockResponse,
    dependencies=[Depends(supplier_only)]
)
async def get_stock(
    stock_id: UUID,
    service: StockService = Depends(get_stock_service)
):
    """Get stock by ID"""
    return await service.get_stock(stock_id)


@router.get(
    "/",
    response_model=List[StockResponse],
    dependencies=[Depends(supplier_only)]
)
async def list_stocks(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    supplier_id: Optional[int] = Query(None),
    product_id: Optional[UUID] = Query(None),
    service: StockService = Depends(get_stock_service)
):
    """List all stocks"""
    return await service.get_all_stocks(skip, limit, supplier_id, product_id)
