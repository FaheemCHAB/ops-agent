from typing import Optional
from uuid import UUID
from app.dependencies.auth import get_current_user
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.domain.invoice.invoice_service import InvoiceService
from app.domain.invoice.invoice_schema import (
    InvoiceCreate,
    InvoiceUpdate,
    InvoiceResponse,
    InvoiceListResponse,
    InvoiceSummaryResponse,
    AcceptDecline
)


from app.dependencies.roles import (
    supplier_only,
)

router = APIRouter(
    prefix="/invoices",
    tags=["Invoices"]
)


@router.post(
    "",
    response_model=InvoiceResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(supplier_only)],
    summary="Generate invoice from order",
    description="""
    Generate an invoice automatically from an order.
    
    This endpoint:
    - Fetches all order items
    - Checks stock availability
    - Calculates fulfilled quantities automatically
    - Handles partial fulfillments
    - Updates stock quantities
    
    Simply provide the order_id and the system does the rest!
    """
)
async def generate_invoice(
    payload: InvoiceCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    Generate invoice from order.
    
    Request body:
    ```json
    {
        "order_id": "uuid-of-order",
        "notes": "Optional notes"
    }
    ```
    """
    service = InvoiceService(db)
    try:
        return await service.create_invoice(payload)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


# ============= Get Invoice by ID =============

@router.get(
    "/{invoice_id}",
    response_model=InvoiceResponse,
    summary="Get invoice by ID"
)
async def get_invoice(
    invoice_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Get a specific invoice by its ID with all line items."""
    service = InvoiceService(db)
    invoice = await service.get_invoice(invoice_id)
    if not invoice:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invoice not found"
        )
    return invoice


# ============= Get Invoice by Invoice Number =============

@router.get(
    "/number/{invoice_number}",
    response_model=InvoiceResponse,
    summary="Get invoice by invoice number"
)
async def get_invoice_by_number(
    invoice_number: str,
    db: AsyncSession = Depends(get_db)
):
    """Get invoice by its invoice number (e.g., INV-20241230-0001)."""
    service = InvoiceService(db)
    invoice = await service.get_invoice_by_number(invoice_number)
    if not invoice:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invoice not found"
        )
    return invoice


# ============= Get Invoice by Order ID =============

@router.get(
    "/order/{order_id}",
    response_model=InvoiceResponse,
    summary="Get invoice for an order"
)
async def get_invoice_by_order(
    order_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """
    Get the invoice associated with a specific order.
    Useful to check if an order has been invoiced.
    """
    service = InvoiceService(db)
    invoice = await service.get_invoice_by_order(order_id)
    if not invoice:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invoice not found for this order"
        )
    return invoice


# ============= Check if Order is Invoiced =============

@router.get(
    "/order/{order_id}/exists",
    response_model=dict,
    summary="Check if order has an invoice"
)
async def check_order_invoiced(
    order_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """
    Check if an order already has an invoice.
    Returns invoice details if exists, or indicates no invoice found.
    """
    service = InvoiceService(db)
    invoice = await service.get_invoice_by_order(order_id)
    
    return {
        "order_id": order_id,
        "has_invoice": invoice is not None,
        "invoice_number": invoice.invoice_number if invoice else None,
        "invoice_id": invoice.id if invoice else None
    }


# ============= List Invoices (Paginated) =============

@router.get(
    "",
    response_model=InvoiceListResponse,
    summary="List all invoices"
)
async def list_invoices(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    order_id: Optional[UUID] = Query(None, description="Filter by order ID"),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user)
):
    """
    Get paginated list of invoices.
    Optionally filter by order_id.
    """
    service = InvoiceService(db)
    return await service.get_all_invoices(
        page=page,
        page_size=page_size,
        order_id=order_id,
        current_user=current_user
    )


# ============= Update Invoice =============

@router.patch(
    "/{invoice_id}",
    response_model=InvoiceResponse,
    summary="Update invoice notes"
)
async def update_invoice(
    invoice_id: UUID,
    payload: InvoiceUpdate,
    db: AsyncSession = Depends(get_db)
):
    """
    Update invoice (currently only notes can be updated).
    Invoice items and amounts are immutable for audit purposes.
    """
    service = InvoiceService(db)
    invoice = await service.update_invoice(invoice_id, payload)
    if not invoice:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invoice not found"
        )
    return invoice


# ============= Delete Invoice =============

@router.delete(
    "/{invoice_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete invoice"
)
async def delete_invoice(
    invoice_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """
    Delete an invoice.
    This will restore stock quantities and remove all invoice items.
    Use with caution - this is typically not recommended in production.
    """
    service = InvoiceService(db)
    deleted = await service.delete_invoice(invoice_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invoice not found"
        )
    return None


# ============= Invoice Summary =============

@router.get(
    "/summary/stats",
    response_model=InvoiceSummaryResponse,
    summary="Get invoice statistics"
)
async def get_invoice_summary(
    db: AsyncSession = Depends(get_db)
):
    """
    Get overall invoice statistics:
    - Total number of invoices
    - Total amount invoiced
    - Total items
    - Partial fulfillment count
    - Average invoice value
    """
    service = InvoiceService(db)
    return await service.get_invoice_summary()

# Accept invoice
@router.post("/accept", status_code=status.HTTP_201_CREATED)
async def payment_accept(
    invoice_data: AcceptDecline,
    db: AsyncSession = Depends(get_db)
):
    service = InvoiceService(db)
    result = await service.invoice_accept(invoice_data.id)
    return result

# Decline invoice
@router.post("/decline", status_code=status.HTTP_201_CREATED)
async def payment_decline(
    invoice_data: AcceptDecline,
    db: AsyncSession = Depends(get_db)
):
    service = InvoiceService(db)
    result = await service.invoice_decline(invoice_data.id)
    return result
