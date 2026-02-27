from pydantic import BaseModel, Field
from uuid import UUID
from typing import Literal
from decimal import Decimal

class PaymentCreate(BaseModel):
    invoice_id: UUID
    mode: Literal["credit", "cash"]
    # retailer_id: UUID
    amount:Decimal

class PaymentResponse(BaseModel):
    id: UUID
    invoice_id: UUID
    mode: str
    retailer_id:UUID
    retailer_name:str
    company_name:str
    invoice_number:str


    class Config:
        from_attributes = True 


