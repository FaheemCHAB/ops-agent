from fastapi import Depends, HTTPException, Security, status
from fastapi.security.api_key import APIKeyHeader
from jose import jwt, JWTError
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from app.core.config import settings
from app.core.database import get_db
from app.domain.user.user_repository import UserRepository

API_KEY_NAME = "Authorization"
api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=False)

SECRET_KEY = settings.JWT_SECRET
ALGORITHM = "HS256"

async def get_current_user(
    api_key: str = Security(api_key_header),
    db: AsyncSession = Depends(get_db)
):
    if not api_key or not api_key.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = api_key.replace("Bearer ", "")

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid token")

        user_uuid = UUID(user_id)  # <-- SAFE conversion
    except (JWTError, ValueError):
        raise HTTPException(status_code=401, detail="Invalid token")

    user = await UserRepository.get_by_id(db, user_uuid)
    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    return user