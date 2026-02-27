from typing import List, Optional
from uuid import UUID
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models.invoiceItem.invoiceItem import InvoiceItem


class InvoiceItemRepository:
    """Repository for invoice item database operations"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, invoice_item: InvoiceItem) -> InvoiceItem:
        """Create a new invoice item"""
        self.db.add(invoice_item)
        await self.db.commit()
        await self.db.refresh(invoice_item)
        return invoice_item

    async def create_many(self, invoice_items: List[InvoiceItem]) -> List[InvoiceItem]:
        """Create multiple invoice items"""
        self.db.add_all(invoice_items)
        await self.db.commit()
        for item in invoice_items:
            await self.db.refresh(item)
        return invoice_items

    async def get_by_id(self, item_id: UUID) -> Optional[InvoiceItem]:
        """Get invoice item by ID"""
        stmt = select(InvoiceItem).where(InvoiceItem.id == item_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_invoice_id(self, invoice_id: UUID) -> List[InvoiceItem]:
        """Get all items for a specific invoice"""
        stmt = (
            select(InvoiceItem)
            .where(InvoiceItem.invoice_id == invoice_id)
            .order_by(InvoiceItem.created_at)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_by_order_item_id(self, order_item_id: UUID) -> Optional[InvoiceItem]:
        """Get invoice item by order item ID"""
        stmt = select(InvoiceItem).where(InvoiceItem.order_item_id == order_item_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_product_id(self, product_id: UUID) -> List[InvoiceItem]:
        """Get all invoice items for a specific product"""
        stmt = (
            select(InvoiceItem)
            .where(InvoiceItem.product_id == product_id)
            .order_by(InvoiceItem.created_at.desc())
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_partial_fulfillments(self) -> List[InvoiceItem]:
        """Get all invoice items with partial fulfillment"""
        stmt = (
            select(InvoiceItem)
            .where(InvoiceItem.is_partial_fulfillment == True)
            .order_by(InvoiceItem.created_at.desc())
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def update(self, invoice_item: InvoiceItem) -> InvoiceItem:
        """Update invoice item"""
        await self.db.commit()
        await self.db.refresh(invoice_item)
        return invoice_item

    async def delete(self, invoice_item: InvoiceItem):
        """Delete invoice item"""
        await self.db.delete(invoice_item)
        await self.db.commit()

    async def delete_by_invoice_id(self, invoice_id: UUID):
        """Delete all items for a specific invoice"""
        stmt = select(InvoiceItem).where(InvoiceItem.invoice_id == invoice_id)
        result = await self.db.execute(stmt)
        items = result.scalars().all()
        
        for item in items:
            await self.db.delete(item)
        
        await self.db.commit()

    async def exists_by_id(self, item_id: UUID) -> bool:
        """Check if invoice item exists by ID"""
        stmt = select(func.count()).where(InvoiceItem.id == item_id)
        result = await self.db.execute(stmt)
        return result.scalar() > 0

    async def exists_by_order_item_id(self, order_item_id: UUID) -> bool:
        """Check if invoice item exists by order item ID"""
        stmt = select(func.count()).where(InvoiceItem.order_item_id == order_item_id)
        result = await self.db.execute(stmt)
        return result.scalar() > 0

    async def count_by_invoice_id(self, invoice_id: UUID) -> int:
        """Count items for a specific invoice"""
        stmt = select(func.count()).where(InvoiceItem.invoice_id == invoice_id)
        result = await self.db.execute(stmt)
        return result.scalar() or 0

    async def get_total_by_invoice_id(self, invoice_id: UUID) -> float:
        """Calculate total subtotal for all items in an invoice"""
        stmt = select(func.sum(InvoiceItem.subtotal)).where(
            InvoiceItem.invoice_id == invoice_id
        )
        result = await self.db.execute(stmt)
        return result.scalar() or 0.0

    async def get_items_with_shortages(self) -> List[InvoiceItem]:
        """Get all items where fulfilled quantity is less than requested"""
        stmt = (
            select(InvoiceItem)
            .where(InvoiceItem.fulfilled_quantity < InvoiceItem.requested_quantity)
            .order_by(InvoiceItem.created_at.desc())
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_item_statistics(self) -> dict:
        """Get statistics about invoice items"""
        # Total items
        total_stmt = select(func.count(InvoiceItem.id))
        total_result = await self.db.execute(total_stmt)
        total_items = total_result.scalar() or 0

        # Total fulfilled quantity
        fulfilled_stmt = select(func.sum(InvoiceItem.fulfilled_quantity))
        fulfilled_result = await self.db.execute(fulfilled_stmt)
        total_fulfilled = fulfilled_result.scalar() or 0

        # Total requested quantity
        requested_stmt = select(func.sum(InvoiceItem.requested_quantity))
        requested_result = await self.db.execute(requested_stmt)
        total_requested = requested_result.scalar() or 0

        # Partial fulfillment count
        partial_stmt = select(func.count()).where(
            InvoiceItem.is_partial_fulfillment == True
        )
        partial_result = await self.db.execute(partial_stmt)
        partial_count = partial_result.scalar() or 0

        # Total value
        value_stmt = select(func.sum(InvoiceItem.subtotal))
        value_result = await self.db.execute(value_stmt)
        total_value = value_result.scalar() or 0

        return {
            "total_items": total_items,
            "total_fulfilled_quantity": float(total_fulfilled),
            "total_requested_quantity": float(total_requested),
            "partial_fulfillment_count": partial_count,
            "total_value": float(total_value),
            "fulfillment_rate": (
                (float(total_fulfilled) / float(total_requested) * 100)
                if total_requested > 0 else 0
            )
        }