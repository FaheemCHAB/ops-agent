from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from uuid import UUID

from app.domain.models.category import Category
from app.domain.category.category_schema import CategoryCreate, CategoryUpdate


class CategoryRepository:

    async def create(self, db: AsyncSession, category: CategoryCreate):
        db_category = Category(name=category.name)
        db.add(db_category)
        await db.commit()
        await db.refresh(db_category)
        return db_category

    async def get_all(self, db: AsyncSession):
        result = await db.execute(select(Category))
        return result.scalars().all()

    async def get_by_id(self, db: AsyncSession, category_id: UUID):
        result = await db.execute(
            select(Category).where(Category.id == category_id)
        )
        return result.scalar_one_or_none()

    async def update(self, db: AsyncSession, category_id: UUID, category: CategoryUpdate):
        db_category = await self.get_by_id(db, category_id)
        if not db_category:
            return None

        db_category.name = category.name
        await db.commit()
        await db.refresh(db_category)
        return db_category

    async def delete(self, db: AsyncSession, category_id: UUID):
        db_category = await self.get_by_id(db, category_id)
        if not db_category:
            return None

        await db.delete(db_category)
        await db.commit()
        return db_category
