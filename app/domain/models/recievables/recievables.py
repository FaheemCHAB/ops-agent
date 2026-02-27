from sqlalchemy import Column, ForeignKey, Numeric, Date
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid

from app.core.database import Base


class Receivable(Base):
    __tablename__ = "receivables"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    payment_id = Column(UUID(as_uuid=True), ForeignKey("payments.id"), nullable=False)
    invoice_id = Column(UUID(as_uuid=True), ForeignKey("invoices.id"), nullable=False)

    payables = Column(Numeric(10, 2), nullable=False)
    total_amount_paid = Column(Numeric(10, 2), nullable=False, default=0)
    amount_paid = Column(Numeric(10, 2), nullable=False, default=0)
    amount_pending = Column(Numeric(10, 2), nullable=False, default=0)

    payment_date = Column(Date, nullable=False)

    payment = relationship("Payment", back_populates="receivables")
    invoice = relationship("Invoice", back_populates="receivables")
