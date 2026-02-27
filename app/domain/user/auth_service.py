from fastapi import HTTPException, status
from app.domain.models.user import User
from app.domain.models.user.enums import UserRole
from app.domain.user.user_repository import UserRepository
from app.core.security import create_access_token

class AuthService:

    @staticmethod
    async def register_retailer(db, data):
        existing = await UserRepository.get_by_email(db, data.email)
        if existing:
            raise HTTPException(status_code=400, detail="Email already registered")

        user = User(
            name=data.name,
            company_name=data.company_name,
            email=data.email,
            password=data.password,  
            role=UserRole.RETAILER
        )
        return await UserRepository.create(db, user)

    @staticmethod
    async def login(db, data):
        user = await UserRepository.get_by_email(db, data.email)
        if not user or user.password != data.password:
            raise HTTPException(status_code=401, detail="Invalid credentials")

        token = create_access_token({
            "sub": str(user.id),
            "role": user.role.value
        })
        return token
