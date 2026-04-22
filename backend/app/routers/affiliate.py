"""Affiliate click tracking and redirect."""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import RedirectResponse
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db, get_optional_user

router = APIRouter(prefix="/api/v1", tags=["affiliate"])


@router.get("/affiliate/click/{drug_id}/{pharmacy_id}")
async def track_click(
    drug_id: str,
    pharmacy_id: str,
    user: dict | None = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db),
):
    # Record click
    user_id = user["id"] if user else None
    await db.execute(
        text("""
            INSERT INTO affiliate_clicks (user_id, drug_id, pharmacy_id)
            VALUES (:uid::uuid, :did::uuid, :pid::uuid)
        """) if user_id else text("""
            INSERT INTO affiliate_clicks (drug_id, pharmacy_id)
            VALUES (:did::uuid, :pid::uuid)
        """),
        {"uid": user_id, "did": drug_id, "pid": pharmacy_id} if user_id
        else {"did": drug_id, "pid": pharmacy_id},
    )
    await db.commit()

    # Get redirect URL
    result = await db.execute(
        text("SELECT affiliate_url_tmpl, website_url FROM pharmacies WHERE id = :pid::uuid"),
        {"pid": pharmacy_id},
    )
    pharmacy = result.mappings().first()
    if not pharmacy:
        raise HTTPException(404, "Pharmacy not found")

    redirect_url = pharmacy["affiliate_url_tmpl"] or pharmacy["website_url"] or "/"
    return RedirectResponse(url=redirect_url, status_code=302)
