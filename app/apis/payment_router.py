from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
from uuid import UUID

from app.core.database import get_db
from app.dependencies.auth import get_current_user
from app.domain.payments.payment_schema import PaymentCreate, PaymentResponse
from app.domain.payments.payment_service import PaymentService

router = APIRouter(
    prefix="/payments",
    tags=["Payments"]
)

# ================= CREATE PAYMENT =================

@router.post(
    "/",
    response_model=PaymentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_payment_data(
    payment_data: PaymentCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user)
):
    service = PaymentService(db)
    return await service.create_payment(payment_data, current_user)


# ================= GET PAYMENTS =================

@router.get(
    "/",
    response_model=List[PaymentResponse],
    status_code=status.HTTP_200_OK
)
async def get_all_payments(
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user)
):
    service = PaymentService(db)
    return await service.get_all_payments(current_user)


@router.get(
    "/invoice/{invoice_id}",
    response_model=List[PaymentResponse],
    status_code=status.HTTP_200_OK
)
async def get_payments_by_invoice_id(
    invoice_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user)
):
    service = PaymentService(db)
    return await service.get_payments_by_invoice_id(invoice_id, current_user)


@router.get(
    "/{payment_id}",
    response_model=PaymentResponse,
    status_code=status.HTTP_200_OK
)
async def get_payment_by_id(
    payment_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user)
):
    service = PaymentService(db)
    payment = await service.get_payment_by_id(payment_id)

    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")

    return payment


# ================= CONFIRM PAYMENT =================

@router.post(
    "/{payment_id}/confirm",
    status_code=status.HTTP_200_OK
)
async def confirm_payment(
    payment_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user)
):
    service = PaymentService(db)
    return await service.confirm_payment(payment_id)
