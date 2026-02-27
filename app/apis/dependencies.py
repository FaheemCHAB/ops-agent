from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import Depends

from app.core.database import get_db
from app.domain.stock.stock_repository import StockRepository
from app.domain.stock.stock_service import StockService

# Repository Dependencies

#Automatically injects the database session
#Create Stock Repository instance
def get_stock_repository(db: AsyncSession = Depends(get_db)) -> StockRepository:
   return StockRepository(db)

# Service Dependencies

# Create Stock Service instance
# Automatically injects repository
def get_stock_service(
    repository: StockRepository = Depends(get_stock_repository)
    ) -> StockService:
    
    return StockService(repository)
