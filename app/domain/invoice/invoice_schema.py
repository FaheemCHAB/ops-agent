from datetime import datetime
from decimal import Decimal
from typing import List, Optional
from uuid import UUID
from pydantic import BaseModel, Field
from app.domain.models.enums.invoice_status import InvoiceStatus
from app.domain.user.user_schema import RetailerInfoResponse

class InvoiceCreate(BaseModel):
    """
    Simplified: Only need order_id and optional notes
    Everything else is calculated automatically
    """
    order_id: UUID
    quantity_supplied:int
    notes: Optional[str] = Field(None, max_length=500)


class InvoiceUpdate(BaseModel):
    """Schema for updating an invoice"""
    notes: Optional[str] = Field(None, max_length=500)


class InvoiceItemResponse(BaseModel):
    """Response for individual invoice items"""
    id: UUID
    invoice_id: UUID
    order_item_id: UUID
    product_id: UUID
    product_name: str
    product_sku: Optional[str]
    requested_quantity: int  # Changed to int
    available_quantity: int  # Changed to int
    fulfilled_quantity: int  # Changed to int
    unit_price: Decimal
    subtotal: Decimal
    is_partial_fulfillment: bool
    shortage_reason: Optional[str]
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True


class InvoiceResponse(BaseModel):
    id: UUID
    invoice_number: str
    order_id: UUID

    retailer: Optional[RetailerInfoResponse] = None  # ✅ FIX

    subtotal: Decimal
    tax_amount: Decimal
    total_amount: Decimal

    created_at: datetime
    updated_at: Optional[datetime]
    notes: Optional[str]

    items: List[InvoiceItemResponse] = []
    status: InvoiceStatus

    class Config:
        from_attributes = True

class InvoiceListResponse(BaseModel):
    """Schema for paginated invoice list"""
    invoices: List[InvoiceResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class InvoiceSummaryResponse(BaseModel):
    """Schema for invoice summary statistics"""
    total_invoices: int
    total_amount: Decimal
    total_items: int
    partial_fulfillment_count: int
    average_invoice_value: Decimal

class AcceptDecline(BaseModel):
    id: UUID
