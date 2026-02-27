from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.domain.invoiceItem.invoice_item_service import InvoiceItemService
from app.domain.invoiceItem.invoice_item_schema import (
    InvoiceItemResponse,
    InvoiceItemUpdate
)

router = APIRouter(prefix="/invoice-items", tags=["invoice-items"])


@router.get(
    "/",
    response_model=List[InvoiceItemResponse],
    summary="Get invoice items by invoice ID"
)
async def get_invoice_items(
    invoice_id: UUID = Query(..., description="Invoice ID to filter items"),
    db: AsyncSession = Depends(get_db)
):
    """
    Get all invoice items for a specific invoice.
    
    - **invoice_id**: The ID of the invoice
    """
    service = InvoiceItemService(db)
    return await service.get_items_by_invoice(invoice_id)


@router.get(
    "/statistics",
    response_model=dict,
    summary="Get invoice item statistics"
)
async def get_item_statistics(db: AsyncSession = Depends(get_db)):
    """
    Get statistics about invoice items.
    
    Returns:
    - Total number of items
    - Total fulfilled quantity
    - Total requested quantity
    - Number of partial fulfillments
    - Total value
    - Fulfillment rate percentage
    """
    service = InvoiceItemService(db)
    return await service.get_item_statistics()


@router.get(
    "/partial-fulfillments",
    response_model=List[InvoiceItemResponse],
    summary="Get items with partial fulfillment"
)
async def get_partial_fulfillments(db: AsyncSession = Depends(get_db)):
    """
    Get all invoice items that have partial fulfillment.
    
    These are items where the fulfilled quantity is less than the requested quantity.
    """
    service = InvoiceItemService(db)
    return await service.get_partial_fulfillments()


@router.get(
    "/shortages",
    response_model=List[InvoiceItemResponse],
    summary="Get items with shortages"
)
async def get_items_with_shortages(db: AsyncSession = Depends(get_db)):
    """
    Get all invoice items where fulfilled quantity is less than requested quantity.
    """
    service = InvoiceItemService(db)
    return await service.get_items_with_shortages()


@router.get(
    "/product/{product_id}",
    response_model=List[InvoiceItemResponse],
    summary="Get invoice items by product ID"
)
async def get_items_by_product(
    product_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """
    Get all invoice items for a specific product.
    
    Useful for tracking product sales history.
    """
    service = InvoiceItemService(db)
    return await service.get_items_by_product(product_id)


@router.get(
    "/order-item/{order_item_id}",
    response_model=InvoiceItemResponse,
    summary="Get invoice item by order item ID"
)
async def get_item_by_order_item(
    order_item_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """
    Get the invoice item associated with a specific order item.
    """
    service = InvoiceItemService(db)
    item = await service.get_item_by_order_item(order_item_id)
    
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No invoice item found for order item {order_item_id}"
        )
    
    return item


@router.get(
    "/check-invoiced/{order_item_id}",
    response_model=dict,
    summary="Check if order item is invoiced"
)
async def check_order_item_invoiced(
    order_item_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """
    Check if a specific order item has already been invoiced.
    
    Returns:
    - **invoiced**: Boolean indicating if the order item is invoiced
    - **order_item_id**: The order item ID that was checked
    """
    service = InvoiceItemService(db)
    invoiced = await service.check_order_item_invoiced(order_item_id)
    
    return {
        "invoiced": invoiced,
        "order_item_id": order_item_id
    }


@router.get(
    "/{item_id}",
    response_model=InvoiceItemResponse,
    summary="Get invoice item by ID"
)
async def get_invoice_item(
    item_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """
    Get a specific invoice item by its ID.
    """
    service = InvoiceItemService(db)
    item = await service.get_item(item_id)
    
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Invoice item with ID {item_id} not found"
        )
    
    return item


@router.patch(
    "/{item_id}",
    response_model=InvoiceItemResponse,
    summary="Update invoice item"
)
async def update_invoice_item(
    item_id: UUID,
    item_data: InvoiceItemUpdate,
    db: AsyncSession = Depends(get_db)
):
    """
    Update an invoice item.
    
    Updating quantities or prices will automatically recalculate:
    - Item subtotal
    - Invoice totals (subtotal, tax, total)
    - Partial fulfillment status
    
    Fields that can be updated:
    - **product_name**: Product name
    - **product_sku**: Product SKU
    - **available_quantity**: Available quantity
    - **fulfilled_quantity**: Fulfilled quantity (must not exceed requested)
    - **unit_price**: Unit price
    - **is_partial_fulfillment**: Partial fulfillment flag
    - **shortage_reason**: Reason for shortage
    """
    service = InvoiceItemService(db)
    
    try:
        item = await service.update_item(item_id, item_data)
        
        if not item:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Invoice item with ID {item_id} not found"
            )
        
        return item
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update invoice item: {str(e)}"
        )


@router.delete(
    "/{item_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete invoice item"
)
async def delete_invoice_item(
    item_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """
    Delete an invoice item.
    
    This will automatically recalculate the parent invoice totals.
    """
    service = InvoiceItemService(db)
    deleted = await service.delete_item(item_id)
    
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Invoice item with ID {item_id} not found"
        )
    
    return None



