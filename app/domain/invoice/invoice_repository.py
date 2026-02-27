from typing import List, Optional, Tuple
from uuid import UUID
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.domain.models.order.order import Order
from app.domain.models.invoice.invoice import Invoice
from app.domain.models.invoiceItem.invoiceItem import InvoiceItem


class InvoiceRepository:
    """Repository for invoice database operations"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, invoice: Invoice) -> Invoice:
        """Create a new invoice"""
        self.db.add(invoice)
        await self.db.commit()
        await self.db.refresh(invoice, ["items"])
        return invoice

    async def get_by_id(self,invoice_id: UUID,include_items: bool = True) -> Optional[Invoice]:

        stmt = select(Invoice).where(Invoice.id == invoice_id)

        # Load order + retailer ALWAYS
        stmt = stmt.options(
            selectinload(Invoice.order)
            .selectinload(Order.retailer)
        )

        # Load items optionally
        if include_items:
            stmt = stmt.options(selectinload(Invoice.items))

        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()


    async def get_by_invoice_number(self, invoice_number: str) -> Optional[Invoice]:
        """Get invoice by invoice number"""
        stmt = (
            select(Invoice)
            .options(selectinload(Invoice.items))
            .where(Invoice.invoice_number == invoice_number)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_order_id(self, order_id: UUID) -> Optional[Invoice]:
        """
        Get invoice by order ID (direct relationship)
        Much simpler now that Invoice has order_id foreign key
        """
        stmt = (
            select(Invoice)
            .where(Invoice.order_id == order_id)
            .options(selectinload(Invoice.items))
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_all(
        self,
        page: int = 1,
        page_size: int = 20,
        order_id: Optional[UUID] = None,
        current_user=None
    ) -> Tuple[List[Invoice], int]:
        """
        Get all invoices with pagination and optional filtering
        
        Args:
            page: Page number (1-indexed)
            page_size: Number of items per page
            order_id: Optional order ID to filter by
            
        Returns:
            Tuple of (list of invoices, total count)
        """
        # Base query
        stmt = (
        select(Invoice)
        .join(Invoice.order)
        .options(
            selectinload(Invoice.items),
            selectinload(Invoice.order).selectinload(Order.retailer)
        ))

        if current_user.role == "RETAILER":
            stmt = stmt.where(Order.retailer_id == current_user.id)

        # Filter by order if provided (much simpler now)
        if order_id:
            stmt = stmt.where(Invoice.order_id == order_id)

        # Count total
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total_result = await self.db.execute(count_stmt)
        total = total_result.scalar()

        # Apply pagination
        stmt = stmt.order_by(Invoice.created_at.desc())
        stmt = stmt.offset((page - 1) * page_size).limit(page_size)

        result = await self.db.execute(stmt)
        invoices = result.scalars().all()

        return list(invoices), total

    async def update(self, invoice: Invoice) -> Invoice:
        """Update invoice"""
        await self.db.commit()
        await self.db.refresh(invoice, ["items"])
        return invoice

    async def delete(self, invoice: Invoice):
        """Delete invoice (cascade deletes invoice items)"""
        await self.db.delete(invoice)
        await self.db.commit()

    async def exists_by_invoice_number(self, invoice_number: str) -> bool:
        """Check if invoice exists by invoice number"""
        stmt = select(func.count()).where(Invoice.invoice_number == invoice_number)
        result = await self.db.execute(stmt)
        return result.scalar() > 0

    async def exists_by_order_id(self, order_id: UUID) -> bool:
        """Check if invoice exists for an order"""
        stmt = select(func.count()).where(Invoice.order_id == order_id)
        result = await self.db.execute(stmt)
        return result.scalar() > 0

    async def exists_by_id(self, invoice_id: UUID) -> bool:
        """Check if invoice exists by ID"""
        stmt = select(func.count()).where(Invoice.id == invoice_id)
        result = await self.db.execute(stmt)
        return result.scalar() > 0

    async def get_invoice_summary(self) -> dict:
        """Get invoice summary statistics"""
        # Total invoices
        total_stmt = select(func.count(Invoice.id))
        total_result = await self.db.execute(total_stmt)
        total_invoices = total_result.scalar() or 0

        # Total amount
        amount_stmt = select(func.sum(Invoice.total_amount))
        amount_result = await self.db.execute(amount_stmt)
        total_amount = amount_result.scalar() or 0

        # Total items count
        items_stmt = select(func.count(InvoiceItem.id))
        items_result = await self.db.execute(items_stmt)
        total_items = items_result.scalar() or 0

        # Partial fulfillment count
        partial_stmt = select(func.count(InvoiceItem.id)).where(
            InvoiceItem.is_partial_fulfillment == True
        )
        partial_result = await self.db.execute(partial_stmt)
        partial_count = partial_result.scalar() or 0

        return {
            "total_invoices": total_invoices,
            "total_amount": total_amount,
            "total_items": total_items,
            "partial_fulfillment_count": partial_count,
            "average_invoice_value": total_amount / total_invoices if total_invoices > 0 else 0
        }

    async def get_invoices_by_date_range(
        self,
        start_date,
        end_date,
        page: int = 1,
        page_size: int = 20
    ) -> Tuple[List[Invoice], int]:
        """Get invoices within a date range"""
        stmt = (
            select(Invoice)
            .options(selectinload(Invoice.items))
            .where(
                and_(
                    Invoice.created_at >= start_date,
                    Invoice.created_at <= end_date
                )
            )
        )

        # Count total
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total_result = await self.db.execute(count_stmt)
        total = total_result.scalar()

        # Apply pagination
        stmt = stmt.order_by(Invoice.created_at.desc())
        stmt = stmt.offset((page - 1) * page_size).limit(page_size)

        result = await self.db.execute(stmt)
        invoices = result.scalars().all()

        return list(invoices), total

    async def count_all(self) -> int:
        """Count total number of invoices"""
        stmt = select(func.count(Invoice.id))
        result = await self.db.execute(stmt)
        return result.scalar() or 0

    async def get_latest_invoices(self, limit: int = 10) -> List[Invoice]:
        """Get latest invoices"""
        stmt = (
            select(Invoice)
            .options(selectinload(Invoice.items))
            .order_by(Invoice.created_at.desc())
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())