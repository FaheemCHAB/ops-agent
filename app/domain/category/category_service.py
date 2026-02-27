from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID
from fastapi import HTTPException, status

from app.domain.category.category_repository import CategoryRepository
from app.domain.category.category_schema import CategoryCreate, CategoryUpdate


class CategoryService:

    def __init__(self):
        self.repository = CategoryRepository()

    async def create_category(self, db: AsyncSession, category: CategoryCreate):
        return await self.repository.create(db, category)

    async def get_categories(self, db: AsyncSession):
        return await self.repository.get_all(db)

    async def get_category(self, db: AsyncSession, category_id: UUID):
        category = await self.repository.get_by_id(db, category_id)
        if not category:
            raise HTTPException(status_code=404, detail="Category not found")
        return category

    async def update_category(
        self, db: AsyncSession, category_id: UUID, category: CategoryUpdate
    ):
        updated = await self.repository.update(db, category_id, category)
        if not updated:
            raise HTTPException(status_code=404, detail="Category not found")
        return updated

    async def delete_category(self, db: AsyncSession, category_id: UUID):
        deleted = await self.repository.delete(db, category_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Category not found")
        return {"message": "Category deleted successfully"}
