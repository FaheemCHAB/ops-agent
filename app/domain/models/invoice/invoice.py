from sqlalchemy import Column, DateTime, Numeric, String, ForeignKey,Enum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
from app.domain.models.enums.invoice_status import InvoiceStatus
from app.core.database import Base



class Invoice(Base):
    __tablename__ = "invoices"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    invoice_number = Column(String(50), unique=True, nullable=False, index=True)
    order_id = Column(UUID(as_uuid=True), ForeignKey("orders.id"), nullable=False, unique=True, index=True)
    
    # Financial totals
    subtotal = Column(Numeric(10, 2), nullable=False, default=0)
    tax_amount = Column(Numeric(10, 2), nullable=False, default=0)  # 5% tax
    total_amount = Column(Numeric(10, 2), nullable=False, default=0)  # subtotal + tax
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    notes = Column(String(500), nullable=True)

    status = Column(Enum(InvoiceStatus), nullable=False)

    order = relationship("Order", lazy="selectin")

    # Relationships
    items = relationship("InvoiceItem", back_populates="invoice", cascade="all, delete-orphan", lazy="selectin")
    payments = relationship("Payment",back_populates="invoice",cascade="all, delete-orphan",lazy="selectin")
    payment_history = relationship("PaymentHistory", back_populates="invoice")
    receivables = relationship("Receivable", back_populates="invoice")