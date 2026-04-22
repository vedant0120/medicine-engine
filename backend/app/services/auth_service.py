"""Authentication service — register, login, token management."""
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.utils.security import hash_password, verify_password, create_access_token, create_refresh_token


async def register(email: str, password: str, name: str, session: AsyncSession) -> dict:
    existing = await session.execute(text("SELECT id FROM users WHERE email = :email"), {"email": email})
    if existing.scalar_one_or_none():
        raise ValueError("Email already registered")

    hashed = hash_password(password)
    result = await session.execute(
        text("""
            INSERT INTO users (email, name, auth_provider, password_hash)
            VALUES (:email, :name, 'email', :hash)
            RETURNING id::text, email, name, subscription_tier
        """),
        {"email": email, "name": name, "hash": hashed},
    )
    user = result.mappings().first()
    await session.commit()

    access_token = create_access_token(user["id"], user["email"], user["subscription_tier"])
    refresh_token = create_refresh_token()
    return {"access_token": access_token, "refresh_token": refresh_token, "user": dict(user)}


async def login(email: str, password: str, session: AsyncSession) -> dict:
    result = await session.execute(
        text("SELECT id::text, email, name, password_hash, subscription_tier FROM users WHERE email = :email"),
        {"email": email},
    )
    user = result.mappings().first()
    if not user or not user["password_hash"] or not verify_password(password, user["password_hash"]):
        raise ValueError("Invalid credentials")

    access_token = create_access_token(user["id"], user["email"], user["subscription_tier"])
    refresh_token = create_refresh_token()
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "user": {k: v for k, v in user.items() if k != "password_hash"},
    }


async def get_user_by_id(user_id: str, session: AsyncSession) -> dict | None:
    result = await session.execute(
        text("SELECT id::text, email, name, subscription_tier, subscription_expiry FROM users WHERE id = :id::uuid"),
        {"id": user_id},
    )
    row = result.mappings().first()
    return dict(row) if row else None
