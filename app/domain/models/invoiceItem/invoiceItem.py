from sqlalchemy import Column, DateTime, Numeric, String, Boolean, ForeignKey, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from app.core.database import Base

class InvoiceItem(Base):
    __tablename__ = "invoice_items"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    invoice_id = Column(UUID(as_uuid=True), ForeignKey("invoices.id"), nullable=False, index=True)
    order_item_id = Column(UUID(as_uuid=True), nullable=False, unique=True, index=True)
    product_id = Column(UUID(as_uuid=True), nullable=False, index=True)

    product_name = Column(String(255), nullable=False)
    product_sku = Column(String(100), nullable=True)

    requested_quantity = Column(Integer, nullable=False)
    available_quantity = Column(Integer, nullable=False)
    fulfilled_quantity = Column(Integer, nullable=False)

    unit_price = Column(Numeric(10, 2), nullable=False)
    subtotal = Column(Numeric(10, 2), nullable=False)

    is_partial_fulfillment = Column(Boolean, default=False, nullable=False)
    shortage_reason = Column(String(500), nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    invoice = relationship("Invoice", back_populates="items")

   
