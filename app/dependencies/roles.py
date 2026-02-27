from fastapi import Depends, HTTPException, status
from app.dependencies.auth import get_current_user
from app.domain.models.user.enums import UserRole

async def supplier_only(user=Depends(get_current_user)):
    if user.role != UserRole.SUPPLIER:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Supplier access only")
    return user

async def supplier_or_retailer(user=Depends(get_current_user)):
    if user.role not in (UserRole.SUPPLIER, UserRole.RETAILER):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    return user
