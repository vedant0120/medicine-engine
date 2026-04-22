"""User endpoints — alerts, saved medicines, family, push subscriptions."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db, get_current_user, require_tier
from app.services.alert_service import create_alert, get_user_alerts, delete_alert

router = APIRouter(prefix="/api/v1/users/me", tags=["users"])


# --- Alerts ---

class AlertCreate(BaseModel):
    drug_id: str
    target_price: float
    channel: str = "email"


@router.get("/alerts")
async def list_alerts(user: dict = Depends(require_tier("plus")), db: AsyncSession = Depends(get_db)):
    return await get_user_alerts(user["id"], db)


@router.post("/alerts")
async def add_alert(body: AlertCreate, user: dict = Depends(require_tier("plus")), db: AsyncSession = Depends(get_db)):
    # Check limit: plus=5, family=unlimited
    existing = await get_user_alerts(user["id"], db)
    if user["subscription_tier"] == "plus" and len(existing) >= 5:
        raise HTTPException(400, "Alert limit reached (5 for Plus tier)")
    return await create_alert(user["id"], body.drug_id, body.target_price, body.channel, db)


@router.delete("/alerts/{alert_id}")
async def remove_alert(alert_id: str, user: dict = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    if not await delete_alert(alert_id, user["id"], db):
        raise HTTPException(404, "Alert not found")
    return {"status": "deleted"}


# --- Saved Medicines ---

class SaveMedicine(BaseModel):
    drug_id: str
    label: str | None = None


@router.get("/saved")
async def list_saved(user: dict = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(text("""
        SELECT sm.id::text, sm.drug_id::text, sm.label, sm.created_at, d.canonical_name
        FROM saved_medicines sm JOIN drugs d ON sm.drug_id = d.id
        WHERE sm.user_id = :uid::uuid ORDER BY sm.created_at DESC
    """), {"uid": user["id"]})
    return [dict(r) for r in result.mappings().all()]


@router.post("/saved", status_code=201)
async def save_medicine(body: SaveMedicine, user: dict = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    try:
        result = await db.execute(text("""
            INSERT INTO saved_medicines (user_id, drug_id, label)
            VALUES (:uid::uuid, :did::uuid, :label)
            RETURNING id::text, drug_id::text, label
        """), {"uid": user["id"], "did": body.drug_id, "label": body.label})
        await db.commit()
        return dict(result.mappings().first())
    except Exception:
        raise HTTPException(409, "Medicine already saved")


@router.delete("/saved/{saved_id}")
async def unsave_medicine(saved_id: str, user: dict = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        text("DELETE FROM saved_medicines WHERE id = :sid::uuid AND user_id = :uid::uuid RETURNING id"),
        {"sid": saved_id, "uid": user["id"]},
    )
    await db.commit()
    if not result.scalar_one_or_none():
        raise HTTPException(404, "Not found")
    return {"status": "deleted"}


# --- Family Members ---

class FamilyMemberCreate(BaseModel):
    name: str
    relationship: str | None = None


@router.get("/family")
async def list_family(user: dict = Depends(require_tier("family")), db: AsyncSession = Depends(get_db)):
    result = await db.execute(text("""
        SELECT id::text, name, relationship, created_at FROM family_members
        WHERE user_id = :uid::uuid ORDER BY created_at
    """), {"uid": user["id"]})
    return [dict(r) for r in result.mappings().all()]


@router.post("/family", status_code=201)
async def add_family_member(body: FamilyMemberCreate, user: dict = Depends(require_tier("family")), db: AsyncSession = Depends(get_db)):
    # Check limit: max 5
    existing = await db.execute(text("SELECT COUNT(*) FROM family_members WHERE user_id = :uid::uuid"), {"uid": user["id"]})
    if existing.scalar_one() >= 5:
        raise HTTPException(400, "Family member limit reached (5)")
    result = await db.execute(text("""
        INSERT INTO family_members (user_id, name, relationship)
        VALUES (:uid::uuid, :name, :rel)
        RETURNING id::text, name, relationship
    """), {"uid": user["id"], "name": body.name, "rel": body.relationship})
    await db.commit()
    return dict(result.mappings().first())


@router.delete("/family/{member_id}")
async def remove_family_member(member_id: str, user: dict = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        text("DELETE FROM family_members WHERE id = :mid::uuid AND user_id = :uid::uuid RETURNING id"),
        {"mid": member_id, "uid": user["id"]},
    )
    await db.commit()
    if not result.scalar_one_or_none():
        raise HTTPException(404, "Not found")
    return {"status": "deleted"}


# --- Push Subscriptions ---

class PushSubscribe(BaseModel):
    endpoint: str
    p256dh: str
    auth: str


@router.post("/push/subscribe", status_code=201)
async def push_subscribe(body: PushSubscribe, user: dict = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await db.execute(text("""
        INSERT INTO push_subscriptions (user_id, endpoint, p256dh, auth)
        VALUES (:uid::uuid, :endpoint, :p256dh, :auth)
        ON CONFLICT (endpoint) DO UPDATE SET p256dh = :p256dh, auth = :auth
    """), {"uid": user["id"], "endpoint": body.endpoint, "p256dh": body.p256dh, "auth": body.auth})
    await db.commit()
    return {"status": "subscribed"}


@router.delete("/push/unsubscribe")
async def push_unsubscribe(body: PushSubscribe, user: dict = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await db.execute(text("DELETE FROM push_subscriptions WHERE endpoint = :ep"), {"ep": body.endpoint})
    await db.commit()
    return {"status": "unsubscribed"}
