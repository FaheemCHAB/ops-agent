from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete
from sqlalchemy.orm import selectinload
from typing import List, Optional
from uuid import UUID
from app.domain.models.stock.stock import Stock
from app.domain.stock.stock_schema import StockCreate, StockUpdate

class StockRepository:
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create(self, stock_data: StockCreate) -> Stock:
        """Create new stock entry"""
        stock = Stock(**stock_data.model_dump())
        self.db.add(stock)
        await self.db.commit()
        await self.db.refresh(stock)  # Get auto-generated fields
        # Eagerly load the product relationship
        await self.db.refresh(stock, attribute_names=['product'])
        return stock
    
    async def get_by_id(self, stock_id: UUID) -> Optional[Stock]:
        query = (
        select(Stock)
        .where(Stock.id == stock_id)
        .options(
            selectinload(Stock.product)
        )
    )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
    
    async def get_all(
        self, 
        skip: int = 0, 
        limit: int = 100,
        supplier_id: Optional[int] = None,
        product_id: Optional[UUID] = None
    ) -> List[Stock]:
        """Get all stocks with pagination and filters"""
        query = select(Stock).options(selectinload(Stock.product))
        
        # Apply filters
        if supplier_id:
            query = query.where(Stock.supplier_id == supplier_id)
        if product_id:
            query = query.where(Stock.product_id == product_id)
        
        query = query.offset(skip).limit(limit)
        result = await self.db.execute(query)
        return result.scalars().all()
    
    async def update(self, stock_id: UUID, new_quantity: int) -> Optional[Stock]:
        await self.db.execute(
        update(Stock)
        .where(Stock.id == stock_id)
        .values(stock_quantity=new_quantity)
    )
        await self.db.commit()

        result = await self.db.execute(
        select(Stock)
        .where(Stock.id == stock_id)
        .options(selectinload(Stock.product))
    )
        return result.scalar_one_or_none()

    
    async def delete(self, stock_id: UUID) -> bool:
        """Delete stock entry"""
        stock = await self.get_by_id(stock_id)
        if not stock:
            return False
        
        await self.db.delete(stock)
        await self.db.commit()
        return True
    
    async def get_by_product(self, product_id: UUID) -> List[Stock]:
        """Get all stocks for a specific product"""
        query = select(Stock).where(Stock.product_id == product_id)
        result = await self.db.execute(query)
        return result.scalars().all()