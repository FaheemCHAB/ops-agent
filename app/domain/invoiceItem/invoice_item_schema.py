from datetime import datetime
from decimal import Decimal
from typing import List, Optional
from uuid import UUID
from pydantic import BaseModel, Field, field_validator



class InvoiceItemBase(BaseModel):
    """Base schema for invoice item"""
    order_item_id: UUID
    product_id: UUID
    product_name: str = Field(..., min_length=1, max_length=255)
    product_sku: Optional[str] = Field(None, max_length=100)
    requested_quantity: Decimal = Field(..., gt=0)
    available_quantity: Decimal = Field(..., ge=0)
    fulfilled_quantity: Decimal = Field(..., ge=0)
    unit_price: Decimal = Field(..., ge=0)
    is_partial_fulfillment: bool = False
    shortage_reason: Optional[str] = Field(None, max_length=500)

    @field_validator('fulfilled_quantity')
    @classmethod
    def validate_fulfilled_quantity(cls, v, info):
        if 'requested_quantity' in info.data and v > info.data['requested_quantity']:
            raise ValueError('Fulfilled quantity cannot exceed requested quantity')
        return v


class InvoiceItemCreate(InvoiceItemBase):
    """Schema for creating an invoice item"""
    pass


class InvoiceItemUpdate(BaseModel):
    """Schema for updating an invoice item"""
    product_name: Optional[str] = Field(None, min_length=1, max_length=255)
    product_sku: Optional[str] = Field(None, max_length=100)
    available_quantity: Optional[Decimal] = Field(None, ge=0)
    fulfilled_quantity: Optional[Decimal] = Field(None, ge=0)
    unit_price: Optional[Decimal] = Field(None, ge=0)
    is_partial_fulfillment: Optional[bool] = None
    shortage_reason: Optional[str] = Field(None, max_length=500)


class InvoiceItemResponse(InvoiceItemBase):
    """Schema for invoice item response"""
    id: UUID
    invoice_id: UUID
    subtotal: Decimal
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True




