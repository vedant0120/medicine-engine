from collections.abc import AsyncGenerator

from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.database import async_session_factory
from app.utils.security import decode_access_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login", auto_error=False)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with async_session_factory() as session:
        yield session


async def get_current_user(
    token: str | None = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> dict:
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    payload = decode_access_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    from app.services.auth_service import get_user_by_id
    user = await get_user_by_id(payload["sub"], db)
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user


async def get_optional_user(
    token: str | None = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> dict | None:
    if not token:
        return None
    payload = decode_access_token(token)
    if not payload:
        return None
    from app.services.auth_service import get_user_by_id
    return await get_user_by_id(payload["sub"], db)


def require_tier(minimum_tier: str):
    tier_order = {"free": 0, "plus": 1, "family": 2}

    async def checker(user: dict = Depends(get_current_user)):
        if tier_order.get(user.get("subscription_tier", "free"), 0) < tier_order[minimum_tier]:
            raise HTTPException(status_code=403, detail=f"Requires {minimum_tier} tier")
        return user
    return checker
