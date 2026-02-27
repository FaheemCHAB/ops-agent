from datetime import date
from uuid import UUID
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field


class PaymentHistoryBase(BaseModel):
    payment_date: date
    amount: Decimal


class PaymentHistoryCreate(BaseModel):
    payment_id: UUID
    invoice_id: UUID
    amount: Decimal
    payment_date: date = Field(default_factory=date.today)


class PaymentHistoryResponse(PaymentHistoryBase):
    id: UUID
    payment_id: UUID
    invoice_id: UUID
    retailer_id: UUID
    retailer_name: str
    company_name: str

    model_config = ConfigDict(from_attributes=True)
