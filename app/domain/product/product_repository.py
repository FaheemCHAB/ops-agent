from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from uuid import UUID
from sqlalchemy.orm import selectinload
from app.domain.models.product import Product
from app.domain.product.product_schema import ProductCreate, ProductUpdate


class ProductRepository:

    async def create(self, db: AsyncSession, product: ProductCreate):
        db_product = Product(**product.model_dump())
        db.add(db_product)
        await db.commit()
        await db.refresh(db_product)
        return db_product

    async def get_all(self, db: AsyncSession):
        result = await db.execute(select(Product).options(selectinload(Product.category),selectinload(Product.stocks)))
        return result.scalars().all()

    async def get_by_id(self, db: AsyncSession, product_id: UUID):
        result = await db.execute(select(Product).where(Product.id == product_id).options(selectinload(Product.category),selectinload(Product.stocks)))
        return result.scalar_one_or_none()

    async def update(
        self,
        db: AsyncSession,
        product_id: UUID,
        product: ProductUpdate
    ):
        db_product = await self.get_by_id(db, product_id)
        if not db_product:
            return None

        for key, value in product.model_dump(exclude_unset=True).items():
            setattr(db_product, key, value)

        await db.commit()
        await db.refresh(db_product)
        return db_product

    async def delete(self, db: AsyncSession, product_id: UUID):
        db_product = await self.get_by_id(db, product_id)
        if not db_product:
            return None

        await db.delete(db_product)
        await db.commit()
        return db_product