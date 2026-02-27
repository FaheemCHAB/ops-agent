from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List

from app.core.database import get_db
from app.domain.payment_history.payment_history_service import PaymentHistoryService
from app.domain.payment_history.payment_history_schema import PaymentHistoryResponse

router = APIRouter(
    prefix="/payment-history",
    tags=["Payment History"]
)

@router.get(
    "/",
    response_model=List[PaymentHistoryResponse],
    status_code=status.HTTP_200_OK
)
async def get_all_payment_history(
    db: AsyncSession = Depends(get_db)
):
    service = PaymentHistoryService(db)
    return await service.get_all_history()
