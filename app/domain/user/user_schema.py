from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, EmailStr
from app.domain.models.user.enums import UserRole

class RegisterRequest(BaseModel):
    name: str
    company_name:str
    email: EmailStr
    password: str

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: UUID
    name: str
    company_name:str
    email: EmailStr
    role: UserRole
    created_at: datetime

    class Config:
        from_attributes = True

class RetailerInfoResponse(BaseModel):
    id: UUID
    name: str
    company_name: str

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
