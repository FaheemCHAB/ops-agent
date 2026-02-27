from enum import Enum
from pydantic import BaseModel, Field
from datetime import datetime,date
from typing import Optional
from uuid import UUID

# Base schema with common fields
class StockBase(BaseModel):
    stock_quantity: int = Field(ge=0, description="Stock quantity must be >= 0")
    product_id: UUID
    stock_expiry: Optional[date] = None

# Schema for creating stock (POST request)
class StockCreate(StockBase):
    pass

# Schema for updating stock (PUT/PATCH request)
class StockUpdate(BaseModel):
    stock_quantity: Optional[int] = Field(None, ge=0)
    product_id: Optional[UUID] = Field(None)
    stock_expiry: Optional[date] = None 

# Schema for response (includes id and created_at)
class StockResponse(StockBase):
    id: UUID
    name:str
    created_at: datetime
    
    class Config:
        from_attributes = True  # Allows conversion from ORM model

# Schema with nested relationships
class StockDetailResponse(StockResponse):
    supplier: Optional[dict] = None  # You'll create UserResponse schema
    product: Optional[dict] = None  # You'll create ProductResponse schema


class StockOperation(str, Enum):
    ADD = "add"
    REDUCE = "reduce"
    SET = "set"  # Optional: set to exact quantity

class StockQuantityAdjust(BaseModel):
    operation: StockOperation
    quantity: int = Field(gt=0)  # Always positive