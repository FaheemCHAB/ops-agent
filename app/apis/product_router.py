from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID
from typing import List

from app.core.database import get_db
from app.domain.product.product_service import ProductService
from app.domain.product.product_schema import (
    ProductCreate,
    ProductUpdate,
    ProductResponse
)
from app.dependencies.roles import (
    supplier_only,
    supplier_or_retailer
)

router = APIRouter(
    prefix="/products",
    tags=["Products"]
)

product_service = ProductService()

# -------------------------
# SUPPLIER ONLY
# -------------------------

@router.post(
    "/",
    dependencies=[Depends(supplier_only)]
)
async def create_product(
    product: ProductCreate,
    db: AsyncSession = Depends(get_db)
):
     await product_service.create_product(db, product)
     return "product added successfully"


@router.put(
    "/{product_id}",
    response_model=ProductResponse,
    dependencies=[Depends(supplier_only)]
)
async def update_product(
    product_id: UUID,
    product: ProductUpdate,
    db: AsyncSession = Depends(get_db)
):
    return await product_service.update_product(db, product_id, product)


@router.delete(
    "/{product_id}",
    dependencies=[Depends(supplier_only)]
)
async def delete_product(
    product_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    return await product_service.delete_product(db, product_id)


# -------------------------
# SUPPLIER OR RETAILER
# -------------------------

@router.get(
    "/",
    response_model=List[ProductResponse],
    dependencies=[Depends(supplier_or_retailer)]
)
async def get_products(
    db: AsyncSession = Depends(get_db)
):
    return await product_service.get_products(db)


@router.get(
    "/{product_id}",
    response_model=ProductResponse,
    dependencies=[Depends(supplier_or_retailer)]
)
async def get_product(
    product_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    return await product_service.get_product(db, product_id)
