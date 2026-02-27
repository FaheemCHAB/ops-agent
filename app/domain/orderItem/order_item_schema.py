from pydantic import BaseModel, Field, field_validator
from uuid import UUID
from datetime import datetime
from typing import List, Optional
from decimal import Decimal
from app.domain.models.enums.order_status import OrderStatus



class OrderItemBase(BaseModel):
    product_id: UUID
    quantity: int = Field(..., gt=0, description="Quantity must be greater than 0")


class OrderItemCreate(OrderItemBase):
    pass


class OrderItemUpdate(BaseModel):
    quantity: Optional[int] = Field(None, gt=0)


class OrderItemResponse(BaseModel):
    id: UUID
    order_id:UUID
    product_id: UUID
    product_name: str
    product_sku: Optional[str] = None
    requested_quantity: Decimal  # Changed from 'quantity'
    available_quantity: Decimal
    created_at: datetime
    updated_at: Optional[datetime] = None
    status: OrderStatus
    class Config:
        from_attributes = True

class RetailerOrderItemResponse(BaseModel):
    id: UUID
    order_id: UUID
    product_id: UUID
    product_name: str
    product_sku: Optional[str] = None
    requested_quantity: Decimal  # keep same field type
    created_at: datetime
    updated_at: Optional[datetime] = None
    status: OrderStatus

    class Config:
        from_attributes = True
