from uuid import UUID
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models.recievables.recievables import Receivable
from app.domain.models.payments.payment import Payment
from app.domain.receivables.receivables_schema import ReceivableCreate


class ReceivableRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, receivable: ReceivableCreate):
        receivable_obj = Receivable(
            payment_id=receivable.payment_id,
            invoice_id=receivable.invoice_id,
            payables=receivable.payables,
            total_amount_paid=receivable.total_amount_paid,
            amount_paid=receivable.amount_paid,
            amount_pending=receivable.amount_pending,
            payment_date=receivable.payment_date,
        )
        self.db.add(receivable_obj)
        await self.db.flush()   # no commit here
        return receivable_obj

    async def get_by_invoice_id(self, invoice_id: UUID):
        stmt = (
            select(Receivable)
            .where(Receivable.invoice_id == invoice_id)
            .order_by(Receivable.total_amount_paid.desc())
            .limit(1)
        )
        result = await self.db.execute(stmt)
        return result.scalars().first()

    async def get_all(self):
        stmt = (
            select(
                Receivable,
                Payment.retailer_id,
                Payment.retailer_name,
                Payment.company_name,
            )
            .join(Payment, Payment.id == Receivable.payment_id)
        )

        result = await self.db.execute(stmt)

        return [
            {
                "id": receivable.id,
                "payment_id": receivable.payment_id,
                "invoice_id": receivable.invoice_id,
                "payables": receivable.payables,
                "total_amount_paid": receivable.total_amount_paid,
                "amount_paid": receivable.amount_paid,
                "amount_pending": receivable.amount_pending,
                "payment_date": receivable.payment_date,
                "retailer_id": retailer_id,
                "retailer_name": retailer_name,
                "company_name": company_name,
            }
            for receivable, retailer_id, retailer_name, company_name in result.all()
        ]

    async def get_by_all_invoice_id(self, invoice_id: UUID):
        stmt = (
            select(
                Receivable,
                Payment.retailer_id,
                Payment.retailer_name,
                Payment.company_name,
            )
            .join(Payment, Payment.id == Receivable.payment_id)
            .where(Receivable.invoice_id == invoice_id)
        )

        result = await self.db.execute(stmt)

        return [
            {
                "id": receivable.id,
                "payment_id": receivable.payment_id,
                "invoice_id": receivable.invoice_id,
                "payables": receivable.payables,
                "total_amount_paid": receivable.total_amount_paid,
                "amount_paid": receivable.amount_paid,
                "amount_pending": receivable.amount_pending,
                "payment_date": receivable.payment_date,
                "retailer_id": retailer_id,
                "retailer_name": retailer_name,
                "company_name": company_name,
            }
            for receivable, retailer_id, retailer_name, company_name in result.all()
        ]
