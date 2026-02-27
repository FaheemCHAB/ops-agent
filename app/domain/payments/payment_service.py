from app.domain.payments.payment_repository import PaymentRepository
from app.domain.payments.payment_schema import PaymentCreate
from app.domain.invoice.invoice_repository import InvoiceRepository
from app.domain.user.user_repository import UserRepository
from app.domain.payments.payment_schema import PaymentResponse
from app.domain.payment_history.payment_history_repository import PaymentHistoryRepository
from app.domain.receivables.receivables_repository import ReceivableRepository
from app.domain.payment_history.payment_history_schema import PaymentHistoryCreate
from app.domain.receivables.receivables_schema import ReceivableCreate
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID
from datetime import date
from decimal import Decimal
from app.domain.models.enums.order_status import OrderStatus
from app.domain.order.order_repository import OrderRepository

class PaymentService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.payment_repo = PaymentRepository(db)
        self.invoice_repo = InvoiceRepository(db)
        self.history_repo = PaymentHistoryRepository(db)
        self.receivable_repo = ReceivableRepository(db)
        self.order_repo=OrderRepository(db)
        

    async def create_payment(self, payment_data: PaymentCreate,current_user):
        # 1. Validate invoice exists
        invoice = await self.invoice_repo.get_by_id(payment_data.invoice_id)
        userinfo=await UserRepository.get_by_id(self.db,current_user.id)
        if not invoice:
            raise ValueError("Invoice not found")

        # 2. Extract invoice number and prepare payload
        payment_dict = {
            "invoice_id": payment_data.invoice_id,
            "mode": payment_data.mode,
            "retailer_id": current_user.id,
            "retailer_name": userinfo.name,
            "company_name":userinfo.company_name,
            "invoice_number": invoice.invoice_number,
            "amount": payment_data.amount
        }

        # 3. Save payment via repository
        new_payment = await self.payment_repo.create(payment_dict)

        return PaymentResponse.from_orm(new_payment)
    
    async def get_all_payments(self, current_user):
        if current_user.role == "RETAILER":
            return await self.payment_repo.get_all_by_retailer(
                current_user.id
            )

        # supplier / admin
        return await self.payment_repo.get_all()


    async def get_payment_by_id(self, payment_id: UUID):
        return await self.payment_repo.get_by_id(payment_id)
    
    async def confirm_payment(self, payment_id: UUID):
        payment = await self.payment_repo.get_by_id(payment_id)
        if not payment:
            raise ValueError("Payment not found")

        invoice = await self.invoice_repo.get_by_id(payment.invoice_id)
        if not invoice:
            raise ValueError("Invoice not found")

        order = await self.order_repo.get_by_id(invoice.order_id)

        amount_paid = Decimal(str(payment.amount))

        # Always create payment history
        history = PaymentHistoryCreate(
            payment_id=payment.id,
            invoice_id=invoice.id,
            amount=amount_paid
        )
        await self.history_repo.create_history(history)

        # Credit handling
        if payment.mode == "credit":

            existing_receivable = await self.receivable_repo.get_by_invoice_id(invoice.id)

            payables = Decimal(str(invoice.total_amount))

            if existing_receivable:
                total_amount_paid = (
                    Decimal(str(existing_receivable.total_amount_paid))
                    + amount_paid
                )
            else:
                total_amount_paid = amount_paid

            amount_pending = payables - total_amount_paid

            if amount_pending < 0:
                raise ValueError("Payment exceeds payable amount")

            receivable_data = ReceivableCreate(
                payment_id=payment.id,
                invoice_id=invoice.id,
                payables=payables,
                amount_paid=amount_paid,
                total_amount_paid=total_amount_paid,
                amount_pending=amount_pending
            )

            await self.receivable_repo.create(receivable_data)

            order.status = OrderStatus.CREDIT

        # Cash handling
        elif payment.mode == "cash":
            order.status = OrderStatus.SHIPPED

        else:
            raise ValueError("Invalid payment mode")

        await self.db.commit()

        return {"message": "Payment confirmed successfully"}
    
    async def get_payments_by_invoice_id(
        self,
        invoice_id: UUID,
        current_user
    ):
        if current_user.role == "RETAILER":
            return await self.payment_repo.get_by_invoice_and_retailer(
                invoice_id=invoice_id,
                retailer_id=current_user.id
            )

        # supplier / admin
        return await self.payment_repo.get_by_invoice_id(invoice_id)
