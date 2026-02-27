from pydantic import BaseModel
from uuid import UUID
from datetime import datetime

class ProductBase(BaseModel):
    name: str
    price: float
    category_id: UUID

class ProductCreate(ProductBase):
    pass

class ProductUpdate(ProductBase):
    pass

class ProductResponse(BaseModel):
    id: UUID
    name: str
    price: float
    category_id: UUID
    category_name: str
    stock_quantity: int
    created_at: datetime

    class Config:
        from_attributes = True
