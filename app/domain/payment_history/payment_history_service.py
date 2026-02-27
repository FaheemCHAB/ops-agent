from sqlalchemy.ext.asyncio import AsyncSession
from app.domain.payment_history.payment_history_repository import PaymentHistoryRepository

class PaymentHistoryService:
    def __init__(self, db: AsyncSession):
        self.repo = PaymentHistoryRepository(db)

    async def get_all_history(self):
        return await self.repo.get_all()
