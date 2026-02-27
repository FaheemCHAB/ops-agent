from pydantic import BaseModel, Field, field_validator
from uuid import UUID
from datetime import datetime
from typing import List, Optional
from decimal import Decimal

from app.domain.models.enums.order_status import OrderStatus
from app.domain.orderItem.order_item_schema import OrderItemCreate, OrderItemResponse,RetailerOrderItemResponse

class OrderBase(BaseModel):
    notes: Optional[str] = Field(None, max_length=500)


class OrderCreate(OrderBase):
    """Schema for creating an order - just items and notes"""
    items: List[OrderItemCreate] = Field(
        ..., 
        min_length=1, 
        description="At least one item required"
    )

    @field_validator('items')
    @classmethod
    def validate_items(cls, v):
        if not v:
            raise ValueError('Order must contain at least one item')
        return v


class OrderUpdate(BaseModel):
    """Schema for updating order status and notes"""
    status: Optional[OrderStatus] = None
    notes: Optional[str] = Field(None, max_length=500)


class OrderStatusUpdate(BaseModel):
    """Schema for updating order status with reason"""
    status: OrderStatus
    notes: Optional[str] = Field(None, max_length=500, description="Reason for status change")


class OrderResponse(BaseModel):
    """Schema for order response - NO PRICING FIELDS"""
    id: UUID
    retailer_id: UUID
    retailer_name: Optional[str] = None
    retailer_company_name: Optional[str] = None
    status: OrderStatus
    notes: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    items: List[OrderItemResponse] = []

    class Config:
        from_attributes = True

    @classmethod
    def from_orm(cls, obj):
        """Convert ORM object to Pydantic model"""
        return cls(
            id=obj.id,
            retailer_id=obj.retailer_id,
            retailer_name=getattr(obj.retailer, "name", None),
            retailer_company_name=getattr(obj.retailer, "company_name", None),
            status=obj.status,
            notes=obj.notes,
            created_at=obj.created_at,
            updated_at=obj.updated_at,
            items=[OrderItemResponse.from_orm(item) for item in obj.items]
        )


class OrderListResponse(BaseModel):
    """Schema for order list response - simplified view"""
    id: UUID
    retailer_id: UUID
    status: OrderStatus
    created_at: datetime
    item_count: int
    notes: Optional[str] = None

    class Config:
        from_attributes = True


class OrderDetailResponse(BaseModel):
    """Schema for detailed order view with invoice status"""
    id: UUID
    retailer_id: UUID
    status: OrderStatus
    notes: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    items: List[OrderItemResponse] = []
    has_invoice: bool = False  # Indicates if any items are invoiced
    is_fully_invoiced: bool = False  # All items invoiced

    class Config:
        from_attributes = True


class PaginatedOrderResponse(BaseModel):
    """Schema for paginated order list"""
    items: List[OrderListResponse]
    total: int
    page: int
    page_size: int
    total_pages: int        

class RetailerOrderResponse(BaseModel):
    id: UUID
    retailer_id: UUID
    retailer_name: Optional[str] = None
    retailer_company_name: Optional[str] = None
    status: OrderStatus
    notes: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    items: List[RetailerOrderItemResponse] = []

    class Config:
        from_attributes = True

    @classmethod
    def from_orm(cls, obj):
        return cls(
            id=obj.id,
            retailer_id=obj.retailer_id,
            retailer_name=getattr(obj.retailer, "name", None),
            retailer_company_name=getattr(obj.retailer, "company_name", None),
            status=obj.status,
            notes=obj.notes,
            created_at=obj.created_at,
            updated_at=obj.updated_at,
            items=[RetailerOrderItemResponse.model_validate(item) for item in obj.items]
        )
                                                                                                                                                                                                                                                                                                                 