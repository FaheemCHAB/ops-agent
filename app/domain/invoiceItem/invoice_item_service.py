from decimal import Decimal
from typing import List, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models.invoiceItem import invoiceItem
from app.domain.invoiceItem.invoice_item_repository import InvoiceItemRepository
from app.domain.invoiceItem.invoice_item_schema import (
    InvoiceItemResponse,
    InvoiceItemUpdate,
)



class InvoiceItemService:
    """Service layer for invoice item business logic"""

    def __init__(self, db: AsyncSession):
        self.repository = InvoiceItemRepository(db)
        self.db = db

    async def get_item(self, item_id: UUID) -> Optional[InvoiceItemResponse]:
        """Get invoice item by ID"""
        item = await self.repository.get_by_id(item_id)
        return InvoiceItemResponse.model_validate(item) if item else None

    async def get_items_by_invoice(self, invoice_id: UUID) -> List[InvoiceItemResponse]:
        """Get all items for a specific invoice"""
        items = await self.repository.get_by_invoice_id(invoice_id)
        return [InvoiceItemResponse.model_validate(item) for item in items]

    async def get_item_by_order_item(self, order_item_id: UUID) -> Optional[InvoiceItemResponse]:
        """Get invoice item by order item ID"""
        item = await self.repository.get_by_order_item_id(order_item_id)
        return InvoiceItemResponse.model_validate(item) if item else None

    async def get_items_by_product(self, product_id: UUID) -> List[InvoiceItemResponse]:
        """Get all invoice items for a specific product"""
        items = await self.repository.get_by_product_id(product_id)
        return [InvoiceItemResponse.model_validate(item) for item in items]

    async def get_partial_fulfillments(self) -> List[InvoiceItemResponse]:
        """Get all invoice items with partial fulfillment"""
        items = await self.repository.get_partial_fulfillments()
        return [InvoiceItemResponse.model_validate(item) for item in items]

    async def get_items_with_shortages(self) -> List[InvoiceItemResponse]:
        """Get all items where fulfilled quantity is less than requested"""
        items = await self.repository.get_items_with_shortages()
        return [InvoiceItemResponse.model_validate(item) for item in items]

    async def update_item(
        self,
        item_id: UUID,
        item_data: InvoiceItemUpdate
    ) -> Optional[InvoiceItemResponse]:
        """
        Update invoice item
        
        Args:
            item_id: ID of item to update
            item_data: Update data
            
        Returns:
            Updated item or None if not found
            
        Raises:
            ValueError: If validation fails
        """
        item = await self.repository.get_by_id(item_id)
        if not item:
            return None

        # Update fields if provided
        if item_data.product_name is not None:
            item.product_name = item_data.product_name
        
        if item_data.product_sku is not None:
            item.product_sku = item_data.product_sku
        
        if item_data.available_quantity is not None:
            item.available_quantity = item_data.available_quantity
        
        if item_data.fulfilled_quantity is not None:
            # Validate fulfilled quantity doesn't exceed requested
            if item_data.fulfilled_quantity > item.requested_quantity:
                raise ValueError(
                    f"Fulfilled quantity ({item_data.fulfilled_quantity}) "
                    f"cannot exceed requested quantity ({item.requested_quantity})"
                )
            item.fulfilled_quantity = item_data.fulfilled_quantity
            
            # Recalculate subtotal
            item.subtotal = item.fulfilled_quantity * item.unit_price
            
            # Update partial fulfillment flag
            item.is_partial_fulfillment = (
                item.fulfilled_quantity < item.requested_quantity
            )
        
        if item_data.unit_price is not None:
            item.unit_price = item_data.unit_price
            # Recalculate subtotal
            item.subtotal = item.fulfilled_quantity * item.unit_price
        
        if item_data.is_partial_fulfillment is not None:
            item.is_partial_fulfillment = item_data.is_partial_fulfillment
        
        if item_data.shortage_reason is not None:
            item.shortage_reason = item_data.shortage_reason

        # Update the invoice totals
        await self._update_invoice_totals(item.invoice_id)

        updated_item = await self.repository.update(item)
        return InvoiceItemResponse.model_validate(updated_item)

    async def delete_item(self, item_id: UUID) -> bool:
        """
        Delete an invoice item
        
        Args:
            item_id: ID of item to delete
            
        Returns:
            True if deleted, False if not found
        """
        item = await self.repository.get_by_id(item_id)
        if not item:
            return False
        
        invoice_id = item.invoice_id
        await self.repository.delete(item)
        
        # Update invoice totals after deletion
        await self._update_invoice_totals(invoice_id)
        
        return True

    async def get_item_statistics(self) -> dict:
        """Get statistics about invoice items"""
        return await self.repository.get_item_statistics()

    async def check_order_item_invoiced(self, order_item_id: UUID) -> bool:
        """Check if an order item has already been invoiced"""
        return await self.repository.exists_by_order_item_id(order_item_id)

    # ============= Private Helper Methods =============

    async def _update_invoice_totals(self, invoice_id: UUID):
        """
        Recalculate and update invoice totals after item changes
        
        Args:
            invoice_id: ID of invoice to update
        """
        from app.domain.models.invoice.invoice import Invoice
        from sqlalchemy import select

        # Get the invoice
        stmt = select(Invoice).where(Invoice.id == invoice_id)
        result = await self.db.execute(stmt)
        invoice = result.scalar_one_or_none()
        
        if not invoice:
            return

        # Get all items for this invoice
        items = await self.repository.get_by_invoice_id(invoice_id)
        
        # Calculate new totals
        subtotal = sum(item.subtotal for item in items)
        tax_amount = self._calculate_tax(subtotal)
        total_amount = subtotal + tax_amount
        
        # Update invoice
        invoice.subtotal = subtotal
        invoice.tax_amount = tax_amount
        invoice.total_amount = total_amount
        
        await self.db.commit()

    def _calculate_tax(
        self,
        subtotal: Decimal,
        tax_rate: Decimal = Decimal("0.10")
    ) -> Decimal:
        """
        Calculate tax amount
        
        Args:
            subtotal: Subtotal amount
            tax_rate: Tax rate (default 10%)
            
        Returns:
            Tax amount rounded to 2 decimal places
        """
        return (subtotal * tax_rate).quantize(Decimal("0.01"))
   