from datetime import datetime
from decimal import Decimal
from typing import List, Optional
from uuid import UUID
from datetime import date
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.domain.models.enums.invoice_status import InvoiceStatus
from app.domain.models.invoiceItem.invoiceItem import InvoiceItem
from app.domain.models.invoice.invoice import Invoice
from app.domain.models.orderItem.order_item import OrderItem
from app.domain.models.enums.order_status import OrderStatus
from app.domain.models.order.order import Order
from app.domain.models.stock.stock import Stock
from app.domain.models.product.product import Product
from app.domain.invoice.invoice_repository import InvoiceRepository
from app.domain.invoice.invoice_schema import (
    InvoiceCreate,
    InvoiceUpdate,
    InvoiceResponse,
    InvoiceSummaryResponse,
    InvoiceListResponse
)
from app.domain.user.user_schema import RetailerInfoResponse

class InvoiceService:
    """Service layer for invoice business logic"""

    def __init__(self, db: AsyncSession):
        self.repository = InvoiceRepository(db)
        self.db = db

    async def create_invoice(self, invoice_data: InvoiceCreate) -> InvoiceResponse:
        """
        Create invoice automatically from order
        
        This is called when supplier clicks "Generate Invoice"
        - Fetches all order items
        - Checks stock availability
        - Calculates fulfilled quantities automatically
        - Handles partial fulfillments
        
        Args:
            invoice_data: Only needs order_id and optional notes
            
        Returns:
            Created invoice with all calculations done
            
        Raises:
            ValueError: If order doesn't exist or invoice already exists
        """
        # 1. Check if order exists
        order = await self._get_order(invoice_data.order_id)
        if not order:
            raise ValueError(f"Order {invoice_data.order_id} not found")
        
        # 2. Check if invoice already exists for this order
        existing_invoice = await self.repository.get_by_order_id(invoice_data.order_id)
        if existing_invoice:
            raise ValueError(
                f"Invoice already exists for order {invoice_data.order_id}. "
                f"Invoice number: {existing_invoice.invoice_number}"
            )
        
        # 3. Get all order items
        order_items = await self._get_order_items(invoice_data.order_id)
        if not order_items:
            raise ValueError(f"No items found for order {invoice_data.order_id}")
        
        # PRE-VALIDATE STOCK BEFORE CREATING INVOICE
        today = date.today()
        failed_products = []

        for order_item in order_items:
            stock = await self._get_stock(order_item.product_id)
            product = await self._get_product(order_item.product_id)

            if not product:
                failed_products.append({
                    "product_id": str(order_item.product_id),
                    "reason": "Product not found"
                })
                continue

            # Missing stock
            if not stock:
                failed_products.append({
                    "product_id": str(order_item.product_id),
                    "product_name": product.name,
                    "reason": "No stock available"
                })
                continue

            # Zero stock
            if stock.stock_quantity <= 0:
                failed_products.append({
                    "product_id": str(order_item.product_id),
                    "product_name": product.name,
                    "reason": "Out of stock"
                })
                continue

            # Expired stock
            if stock.stock_expiry and stock.stock_expiry < today:
                failed_products.append({
                    "product_id": str(order_item.product_id),
                    "product_name": product.name,
                    "reason": f"Stock expired on {stock.stock_expiry}"
                })

        # If any failures, do not create invoice
        if failed_products:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "message": "Invoice cannot be generated due to stock issues.",
                    "issues": failed_products,
                    
                })
            
        # 4. Generate unique invoice number
        invoice_number = await self._generate_invoice_number()
        
        # 5. Create invoice entity
        invoice = Invoice(
            invoice_number=invoice_number,
            order_id=invoice_data.order_id,
            status=InvoiceStatus.GENERATED,
            subtotal=Decimal("0"),
            tax_amount=Decimal("0"),
            total_amount=Decimal("0"),
            notes=invoice_data.notes
        )
        
        # 6. Process each order item and create invoice items
        for order_item in order_items:
            # Get stock availability
            stock = await self._get_stock(order_item.product_id)
            available_qty = stock.stock_quantity if stock else Decimal("0")
            
            # Get product details
            product = await self._get_product(order_item.product_id)
            if not product:
                raise ValueError(f"Product {order_item.product_id} not found")
            
            # Get price and convert to Decimal
            unit_price = Decimal(str(product.price))
            
            # Calculate fulfilled quantity
            retailer_requested = order_item.requested_quantity
            supplied_qty=invoice_data.quantity_supplied
            #fulfilled_qty = min(supplied_qty, available_qty)
            
            # Determine if partial fulfillment
            is_partial = supplied_qty < retailer_requested
            shortage_reason = None
            if is_partial:
                shortage = retailer_requested - supplied_qty
                shortage_reason = f"Insufficient stock. Short by {shortage} units."
            
            # Calculate item subtotal
            item_subtotal = supplied_qty * unit_price
            
            # Create invoice item
            invoice_item = InvoiceItem(
                # invoice=invoice,
                order_item_id=order_item.id,
                product_id=order_item.product_id,
                product_name=product.name,
                requested_quantity=retailer_requested,
                available_quantity=available_qty,
                fulfilled_quantity=supplied_qty,
                unit_price=unit_price,
                subtotal=item_subtotal,
                is_partial_fulfillment=is_partial,
                shortage_reason=shortage_reason,
                # status=InvoiceStatus.GENERATED,
            )
            invoice.items.append(invoice_item)
            
            # Update stock (reduce by fulfilled quantity)
            if stock and supplied_qty > 0:
                stock.stock_quantity -= supplied_qty
        
        # 7. Calculate invoice totals
        subtotal = sum(item.subtotal for item in invoice.items)
        tax_amount = self._calculate_tax(subtotal)
        total_amount = subtotal + tax_amount
        
        invoice.subtotal = subtotal
        invoice.tax_amount = tax_amount
        invoice.total_amount = total_amount
        
        # 8. Save to database
        created_invoice = await self.repository.create(invoice)

        order.status = OrderStatus.INVOICED
        await self.db.commit()
        
        # 9. Refresh to get all relationships
        await self.db.refresh(created_invoice, ["items"])
        
        # return InvoiceResponse.model_validate(created_invoice)
        response = InvoiceResponse.model_validate(invoice)

        if invoice.order and invoice.order.retailer:
            retailer = invoice.order.retailer
            response.retailer = RetailerInfoResponse(
                id=retailer.id,
                name=retailer.name,
                company_name=retailer.company_name
            )

        return response

    async def get_invoice(self, invoice_id: UUID) -> Optional[InvoiceResponse]:
        invoice = await self.repository.get_by_id(invoice_id)

        if not invoice:
            return None

        response = InvoiceResponse.model_validate(invoice)

        if invoice.order and invoice.order.retailer:
            retailer = invoice.order.retailer
            response.retailer = RetailerInfoResponse(
                id=retailer.id,
                name=retailer.name,
                company_name=retailer.company_name
            )

        return response



    async def get_invoice_by_number(self, invoice_number: str) -> Optional[InvoiceResponse]:
        """Get invoice by invoice number"""
        invoice = await self.repository.get_by_invoice_number(invoice_number)
        return InvoiceResponse.model_validate(invoice) if invoice else None

    async def get_invoice_by_order(self, order_id: UUID) -> Optional[InvoiceResponse]:
        """Get invoice associated with an order"""
        invoice = await self.repository.get_by_order_id(order_id)
        return InvoiceResponse.model_validate(invoice) if invoice else None

    async def get_all_invoices(self,page: int = 1,page_size: int = 20,order_id: Optional[UUID] = None,current_user=None) -> InvoiceListResponse:

        invoices, total = await self.repository.get_all(
            page=page,
            page_size=page_size,
            order_id=order_id,
            current_user=current_user
        )

        responses = []
        for invoice in invoices:
            res = InvoiceResponse.model_validate(invoice)

            if invoice.order and invoice.order.retailer:
                r = invoice.order.retailer
                res.retailer = RetailerInfoResponse(
                    id=r.id,
                    name=r.name,
                    company_name=r.company_name
                )

            responses.append(res)

        total_pages = (total + page_size - 1) // page_size

        return InvoiceListResponse(
            invoices=responses,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages
        )


    async def update_invoice(
        self,
        invoice_id: UUID,
        invoice_data: InvoiceUpdate
    ) -> Optional[InvoiceResponse]:
        """Update invoice (currently only notes)"""
        invoice = await self.repository.get_by_id(invoice_id)
        if not invoice:
            return None
        
        if invoice_data.notes is not None:
            invoice.notes = invoice_data.notes
        
        updated_invoice = await self.repository.update(invoice)
        return InvoiceResponse.model_validate(updated_invoice)

    async def delete_invoice(self, invoice_id: UUID) -> bool:
        """
        Delete an invoice and restore stock quantities
        """
        invoice = await self.repository.get_by_id(invoice_id, include_items=True)
        if not invoice:
            return False
        
        # Restore stock quantities
        for item in invoice.items:
            stock = await self._get_stock(item.product_id)
            if stock:
                stock.quantity += item.fulfilled_quantity
        
        await self.repository.delete(invoice)
        return True

    async def get_invoice_summary(self) -> InvoiceSummaryResponse:
        """Get summary statistics for all invoices"""
        summary = await self.repository.get_invoice_summary()
        return InvoiceSummaryResponse(**summary)

    async def get_invoices_by_date_range(
        self,
        start_date: datetime,
        end_date: datetime,
        page: int = 1,
        page_size: int = 20
    ) -> InvoiceListResponse:
        """Get invoices within a date range"""
        invoices, total = await self.repository.get_invoices_by_date_range(
            start_date, end_date, page, page_size
        )
        
        invoice_responses = [
            InvoiceResponse.model_validate(invoice) 
            for invoice in invoices
        ]
        
        total_pages = (total + page_size - 1) // page_size
        
        return InvoiceListResponse(
            invoices=invoice_responses,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages
        )

    async def get_latest_invoices(self, limit: int = 10) -> List[InvoiceResponse]:
        """Get the most recent invoices"""
        invoices = await self.repository.get_latest_invoices(limit)
        return [InvoiceResponse.model_validate(invoice) for invoice in invoices]

    # ============= Private Helper Methods =============

    async def _get_order(self, order_id: UUID) -> Optional[Order]:
        """Get order by ID"""
        stmt = select(Order).where(Order.id == order_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def _get_order_items(self, order_id: UUID) -> List[OrderItem]:
        """Get all items for an order"""
        stmt = (
            select(OrderItem)
            .where(OrderItem.order_id == order_id)
            .options(selectinload(OrderItem.product))
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def _get_stock(self, product_id: UUID) -> Optional[Stock]:
        """Get stock for a product"""
        stmt = select(Stock).where(Stock.product_id == product_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def _get_product(self, product_id: UUID) -> Optional[Product]:
        """Get product by ID"""
        stmt = select(Product).where(Product.id == product_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def _generate_invoice_number(self) -> str:
        """
        Generate a unique invoice number
        Format: INV-YYYYMMDD-NNNN
        """
        date_str = datetime.utcnow().strftime("%Y%m%d")
        
        counter = 1
        while True:
            invoice_number = f"INV-{date_str}-{counter:04d}"
            exists = await self.repository.exists_by_invoice_number(invoice_number)
            if not exists:
                return invoice_number
            counter += 1
            
            if counter > 9999:
                raise ValueError("Maximum invoices per day reached")

    def _calculate_tax(self, subtotal: Decimal, tax_rate: Decimal = Decimal("0.10")) -> Decimal:
        """Calculate tax amount (default 10%)"""
        return (subtotal * tax_rate).quantize(Decimal("0.01"))
    
    async def invoice_accept(self, id: UUID):
        invoice = await self.repository.get_by_id(id)

        if not invoice:
            raise HTTPException(status_code=404, detail="Invoice not found")

        invoice.status = InvoiceStatus.ACCEPTED
        await self.db.commit()
        await self.db.refresh(invoice)

        return {
            "message": "invoice accepted",
            "invoice_id": invoice.id,
            "amount": invoice.total_amount
        }


    async def invoice_decline(self, id: UUID):
        invoice = await self.repository.get_by_id(id)

        if not invoice:
            raise HTTPException(status_code=404, detail="Invoice not found")

        invoice.status = InvoiceStatus.DECLINED
        await self.db.commit()
        await self.db.refresh(invoice)

        return {
            "message": "invoice declined",
            "invoice_id": invoice.id,
            "amount": invoice.total_amount
        }
