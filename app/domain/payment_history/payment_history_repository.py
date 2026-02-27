from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List

from app.domain.models.payment_history.payment_history import PaymentHistory
from app.domain.models.payments.payment import Payment
from app.domain.payment_history.payment_history_schema import PaymentHistoryCreate


class PaymentHistoryRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_history(self, data: PaymentHistoryCreate):
        history = PaymentHistory(
            payment_id=data.payment_id,
            invoice_id=data.invoice_id,
            amount=data.amount,
            payment_date=data.payment_date,
        )
        self.db.add(history)
        await self.db.flush()
        return history

    async def get_all(self):
        stmt = (
            select(
                PaymentHistory,
                Payment.retailer_id,
                Payment.retailer_name,
                Payment.company_name,
            )
            .join(Payment, Payment.id == PaymentHistory.payment_id)
        )

        result = await self.db.execute(stmt)

        return [
            {
                "id": history.id,
                "payment_id": history.payment_id,
                "invoice_id": history.invoice_id,
                "payment_date": history.payment_date,
                "amount": history.amount,
                "retailer_id": retailer_id,
                "retailer_name": retailer_name,
                "company_name": company_name,
            }
            for history, retailer_id, retailer_name, company_name in result.all()
        ]
