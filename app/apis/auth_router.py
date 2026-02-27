from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.user.user_schema import UserResponse, RegisterRequest, LoginRequest, TokenResponse
from app.domain.user.auth_service import AuthService
from app.dependencies.auth import get_current_user
from app.core.database import get_db

router = APIRouter(prefix="/auth", tags=["Auth"])

@router.post("", response_model=UserResponse, status_code=201)
async def register_retailer(data: RegisterRequest, db: AsyncSession = Depends(get_db)):
    return await AuthService.register_retailer(db, data)

@router.post("/login", response_model=TokenResponse)
async def login(data: LoginRequest, db: AsyncSession = Depends(get_db)):
    token = await AuthService.login(db, data)
    return {"access_token": token}

@router.post("/logout")
async def logout():
    return {"message": "user logged out"}

@router.get("/me", response_model=UserResponse)
async def get_logged_user(current_user=Depends(get_current_user)):
    return current_user
