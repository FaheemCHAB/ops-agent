from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from uuid import UUID
from fastapi import HTTPException

from app.domain.product.product_repository import ProductRepository
from app.domain.product.product_schema import ProductCreate, ProductUpdate,ProductResponse
from app.domain.models.category import Category


class ProductService:

    def __init__(self):
        self.repository = ProductRepository()

    async def create_product(
        self,
        db: AsyncSession,
        product: ProductCreate
    ):
        # validate category
        result = await db.execute(
            select(Category).where(Category.id == product.category_id)
        )
        category = result.scalar_one_or_none()

        if not category:
            raise HTTPException(status_code=400, detail="Invalid category_id")

        return await self.repository.create(db, product)

    async def get_products(self, db: AsyncSession):
        products = await self.repository.get_all(db)

        return [ProductResponse.model_validate(
            {**p.__dict__,"category_name": p.category.name,
             "stock_quantity": p.stocks[0].stock_quantity if p.stocks else 0})for p in products]

    async def get_product(self, db: AsyncSession, product_id: UUID):
        product = await self.repository.get_by_id(db, product_id)

        if not product:
            raise HTTPException(status_code=404, detail="Product not found")

        return ProductResponse.model_validate({**product.__dict__,"category_name": product.category.name,
        "stock_quantity": product.stocks[0].stock_quantity if product.stocks else 0})
    
    async def update_product(
        self,
        db: AsyncSession,
        product_id: UUID,
        product: ProductUpdate
    ):
        updated = await self.repository.update(db, product_id, product)
        if not updated:
            raise HTTPException(status_code=404, detail="Product not found")
        return updated

    async def delete_product(self, db: AsyncSession, product_id: UUID):
        deleted = await self.repository.delete(db, product_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Product not found")
        return {"message": "Product deleted successfully"}
