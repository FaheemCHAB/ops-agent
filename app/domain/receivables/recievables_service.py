from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from app.domain.receivables.receivables_repository import ReceivableRepository


class ReceivableService:
    def __init__(self, db: AsyncSession):
        self.repo = ReceivableRepository(db)

    async def get_all_receivables(self):
        return await self.repo.get_all()

    async def get_by_all_invoice_id(self, invoice_id: UUID):
        return await self.repo.get_by_invoice_id(invoice_id)
