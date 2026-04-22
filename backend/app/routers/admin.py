"""Admin endpoints — scraper health, data freshness, normalization review, affiliate stats."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db, get_current_user

router = APIRouter(prefix="/api/v1/admin", tags=["admin"])


def _require_admin(user: dict = Depends(get_current_user)):
    # Simple admin check — in production, add is_admin column to users table
    if not user.get("is_admin"):
        raise HTTPException(403, "Admin access required")
    return user


@router.get("/scrapers/status")
async def scraper_status(db: AsyncSession = Depends(get_db)):
    result = await db.execute(text("""
        SELECT source,
               MAX(completed_at) as last_run,
               (array_agg(status ORDER BY started_at DESC))[1] as last_status,
               SUM(items_ingested) as total_ingested,
               SUM(items_failed) as total_failed
        FROM scraper_runs
        GROUP BY source
        ORDER BY source
    """))
    return [dict(r) for r in result.mappings().all()]


@router.get("/data-freshness")
async def data_freshness(db: AsyncSession = Depends(get_db)):
    result = await db.execute(text("""
        SELECT p.name as pharmacy, p.type,
               MAX(dp.scraped_at) as last_updated,
               COUNT(dp.id) as price_count
        FROM pharmacies p
        LEFT JOIN drug_prices dp ON p.id = dp.pharmacy_id
        WHERE p.is_active = true
        GROUP BY p.id, p.name, p.type
        ORDER BY last_updated ASC NULLS FIRST
    """))
    return [dict(r) for r in result.mappings().all()]


@router.get("/normalization/queue")
async def normalization_queue(db: AsyncSession = Depends(get_db)):
    result = await db.execute(text("""
        SELECT id::text, canonical_name, salt_composition, created_at
        FROM drugs WHERE needs_review = true
        ORDER BY created_at DESC LIMIT 100
    """))
    return [dict(r) for r in result.mappings().all()]


@router.post("/normalization/resolve")
async def resolve_normalization(
    body: dict,
    db: AsyncSession = Depends(get_db),
):
    unmatched_id = body.get("unmatched_drug_id")
    target_id = body.get("target_drug_id")
    action = body.get("action", "merge")

    if action == "approve":
        await db.execute(
            text("UPDATE drugs SET needs_review = false WHERE id = :id::uuid"),
            {"id": unmatched_id},
        )
    elif action == "merge" and target_id:
        # Move prices and aliases to target, delete unmatched
        await db.execute(text("UPDATE drug_prices SET drug_id = :tid::uuid WHERE drug_id = :uid::uuid"), {"tid": target_id, "uid": unmatched_id})
        await db.execute(text("UPDATE drug_aliases SET drug_id = :tid::uuid WHERE drug_id = :uid::uuid"), {"tid": target_id, "uid": unmatched_id})
        await db.execute(text("DELETE FROM drugs WHERE id = :uid::uuid"), {"uid": unmatched_id})

    await db.commit()
    return {"status": "resolved"}


@router.get("/affiliate/stats")
async def affiliate_stats(db: AsyncSession = Depends(get_db)):
    result = await db.execute(text("""
        SELECT p.name as pharmacy,
               COUNT(ac.id) as total_clicks,
               COUNT(DISTINCT ac.user_id) as unique_users,
               MIN(ac.clicked_at) as first_click,
               MAX(ac.clicked_at) as last_click
        FROM affiliate_clicks ac
        JOIN pharmacies p ON ac.pharmacy_id = p.id
        GROUP BY p.name
        ORDER BY total_clicks DESC
    """))
    return [dict(r) for r in result.mappings().all()]
