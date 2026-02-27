from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID
from typing import List

from app.core.database import get_db
from app.domain.category.category_service import CategoryService
from app.domain.category.category_schema import (
    CategoryCreate,
    CategoryUpdate,
    CategoryResponse
)
from app.dependencies.roles import (
    supplier_only,
    supplier_or_retailer
)

router = APIRouter(
    prefix="/categories",
    tags=["Categories"]
)

category_service = CategoryService()

# -------------------------
# SUPPLIER ONLY
# -------------------------

@router.post(
    "/",
    response_model=CategoryResponse,
    dependencies=[Depends(supplier_only)]
)
async def create_category(
    category: CategoryCreate,
    db: AsyncSession = Depends(get_db)
):
    return await category_service.create_category(db, category)


@router.put(
    "/{category_id}",
    response_model=CategoryResponse,
    dependencies=[Depends(supplier_only)]
)
async def update_category(
    category_id: UUID,
    category: CategoryUpdate,
    db: AsyncSession = Depends(get_db)
):
    return await category_service.update_category(db, category_id, category)


@router.delete(
    "/{category_id}",
    dependencies=[Depends(supplier_only)]
)
async def delete_category(
    category_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    return await category_service.delete_category(db, category_id)


# -------------------------
# SUPPLIER OR RETAILER
# -------------------------

@router.get(
    "/",
    response_model=List[CategoryResponse],
    dependencies=[Depends(supplier_or_retailer)]
)
async def get_categories(
    db: AsyncSession = Depends(get_db)
):
    return await category_service.get_categories(db)


@router.get(
    "/{category_id}",
    response_model=CategoryResponse,
    dependencies=[Depends(supplier_or_retailer)]
)
async def get_category(
    category_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    return await category_service.get_category(db, category_id)
