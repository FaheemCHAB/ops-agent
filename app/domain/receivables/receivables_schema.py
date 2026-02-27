from datetime import date
from uuid import UUID
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field


class ReceivableBase(BaseModel):
    payables: Decimal
    total_amount_paid: Decimal
    amount_paid: Decimal
    amount_pending: Decimal
    payment_date: date

class ReceivableCreate(BaseModel):
    payment_id: UUID
    invoice_id: UUID

    payables: Decimal
    amount_paid: Decimal = Decimal("0.00")
    total_amount_paid: Decimal = Decimal("0.00")
    amount_pending: Decimal

    payment_date: date = Field(default_factory=date.today)

class ReceivableResponse(ReceivableBase):
    id: UUID
    payment_id: UUID
    invoice_id: UUID
    retailer_id: UUID
    retailer_name: str
    company_name: str

    model_config = ConfigDict(from_attributes=True)
