from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID
from typing import List

from app.core.database import get_db
from app.domain.receivables.receivables_schema import ReceivableResponse
from app.domain.receivables.receivables_repository import ReceivableRepository

router = APIRouter(
    prefix="/receivables",
    tags=["Receivables"]
)

@router.get("/", response_model=List[ReceivableResponse])
async def get_all_receivables(db: AsyncSession = Depends(get_db)):
    repo = ReceivableRepository(db)
    receivables = await repo.get_all()
    return receivables

@router.get("/invoice/{invoice_id}", response_model=List[ReceivableResponse])
async def get_receivables_by_invoice_id(
    invoice_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    repo = ReceivableRepository(db)
    receivables = await repo.get_by_all_invoice_id(invoice_id)

    if not receivables:
        raise HTTPException(status_code=404, detail="No receivables found for this invoice")

    return receivables
