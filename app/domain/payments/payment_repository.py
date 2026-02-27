from app.domain.models.payments.payment import Payment
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from uuid import UUID

class PaymentRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, data: dict):
        payment = Payment(**data)
        self.db.add(payment)
        await self.db.commit()
        await self.db.refresh(payment)
        return payment
    
    async def get_all(self):
        result = await self.db.execute(select(Payment))
        return result.scalars().all()

    async def get_by_id(self, payment_id: UUID):
        result = await self.db.execute(
            select(Payment).where(Payment.id == payment_id)
        )
        return result.scalar_one_or_none()
    
    async def get_by_invoice_id(self, invoice_id: UUID):
        stmt = select(Payment).where(Payment.invoice_id == invoice_id)
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def get_all_by_retailer(self, retailer_id: UUID):
        stmt = select(Payment).where(Payment.retailer_id == retailer_id)
        result = await self.db.execute(stmt)
        return result.scalars().all()
    
    async def get_by_invoice_and_retailer(
        self,
        invoice_id: UUID,
        retailer_id: UUID
    ):
        stmt = (
            select(Payment)
            .where(Payment.invoice_id == invoice_id)
            .where(Payment.retailer_id == retailer_id)
        )
        result = await self.db.execute(stmt)
        return result.scalars().all()