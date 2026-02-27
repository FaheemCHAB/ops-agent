from typing import List, Optional
from fastapi import HTTPException, status
from uuid import UUID

from app.domain.stock.stock_repository import StockRepository
from app.domain.stock.stock_schema import StockCreate, StockOperation, StockResponse


class StockService:

    def __init__(self, stock_repo: StockRepository):
        self.stock_repo = stock_repo

    async def create_stock(self, stock_data: StockCreate) -> StockResponse:
        if stock_data.stock_quantity < 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Stock quantity cannot be negative"
            )

        existing_stock = await self.stock_repo.get_by_product(stock_data.product_id)
        if existing_stock:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Product already exists in stock. Update it"
            )

        stock = await self.stock_repo.create(stock_data)
        return self.map_stock_response(stock)

    async def get_stock(self, stock_id: UUID) -> StockResponse:
        stock = await self.stock_repo.get_by_id(stock_id)

        if not stock:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Stock with id {stock_id} not found"
            )

        return self.map_stock_response(stock)

    async def get_all_stocks(
        self,
        skip: int = 0,
        limit: int = 100,
        supplier_id: Optional[int] = None,
        product_id: Optional[int] = None
    ) -> List[StockResponse]:

        stocks = await self.stock_repo.get_all(skip, limit, supplier_id, product_id)

        return [self.map_stock_response(stock) for stock in stocks]

    async def delete_stock(self, stock_id: UUID) -> dict:
        deleted = await self.stock_repo.delete(stock_id)

        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Stock with id {stock_id} not found"
            )

        return {"message": "Stock deleted successfully"}

    async def adjust_stock_quantity(
        self,
        stock_id: UUID,
        operation: StockOperation,
        quantity: int
    ) -> StockResponse:

        stock = await self.stock_repo.get_by_id(stock_id)

        if not stock:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Stock with id {stock_id} not found"
            )

        if operation == StockOperation.ADD:
            new_quantity = stock.stock_quantity + quantity
        elif operation == StockOperation.REDUCE:
            new_quantity = stock.stock_quantity - quantity
        elif operation == StockOperation.SET:
             new_quantity = quantity

        if new_quantity < 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Insufficient stock quantity"
            )

        updated_stock = await self.stock_repo.update(stock_id, new_quantity)

        if not updated_stock:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update stock"
            )

        return self.map_stock_response(updated_stock)

    def map_stock_response(self, stock) -> StockResponse:
        return StockResponse.model_validate({
        "id": stock.id,
        "product_id": stock.product_id,
        "stock_quantity": stock.stock_quantity,
        "name": stock.product.name,
        "stock_expiry":stock.stock_expiry,
        "created_at": stock.created_at
    })

