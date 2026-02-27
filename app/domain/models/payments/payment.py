from sqlalchemy import Column, String,ForeignKey,Numeric
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

import uuid

from app.core.database import Base


class Payment(Base):
    __tablename__ = "payments"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    invoice_id = Column(UUID(as_uuid=True), ForeignKey("invoices.id"), nullable=False)
    mode = Column(String(50), nullable=False)
    retailer_id = Column(UUID(as_uuid=True), nullable=False)
    retailer_name = Column(String(255), nullable=False)
    company_name=Column(String(255), nullable=False)
    invoice_number = Column(String(50), nullable=False)
    amount = Column(Numeric(10, 2), nullable=False, default=0)

    invoice = relationship("Invoice", back_populates="payments")
    receivables = relationship("Receivable", back_populates="payment", cascade="all, delete-orphan")
    history = relationship("PaymentHistory", back_populates="payment", cascade="all, delete-orphan")

