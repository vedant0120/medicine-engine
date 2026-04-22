"""Drug detail, price comparison, alternatives, and history endpoints."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db
from app.services.drug_service import get_drug, get_drug_prices, get_alternatives, get_price_history

router = APIRouter(prefix="/api/v1", tags=["drugs"])


@router.get("/drugs/{drug_id}")
async def drug_detail(drug_id: str, db: AsyncSession = Depends(get_db)):
    drug = await get_drug(drug_id, db)
    if not drug:
        raise HTTPException(status_code=404, detail="Drug not found")
    return drug


@router.get("/drugs/{drug_id}/prices")
async def drug_prices(drug_id: str, db: AsyncSession = Depends(get_db)):
    drug = await get_drug(drug_id, db)
    if not drug:
        raise HTTPException(status_code=404, detail="Drug not found")
    prices = await get_drug_prices(drug_id, db)
    cheapest = prices[0]["price"] if prices else None
    most_expensive = prices[-1]["price"] if prices else None
    return {
        "drug": drug,
        "prices": prices,
        "savings_summary": {
            "cheapest_price": cheapest,
            "most_expensive_price": most_expensive,
            "max_savings_pct": round((1 - cheapest / most_expensive) * 100, 1) if cheapest and most_expensive and most_expensive > 0 else 0,
        },
    }


@router.get("/drugs/{drug_id}/alternatives")
async def drug_alternatives(drug_id: str, db: AsyncSession = Depends(get_db)):
    drug = await get_drug(drug_id, db)
    if not drug:
        raise HTTPException(status_code=404, detail="Drug not found")
    alts = await get_alternatives(drug_id, db)
    return {"drug": drug, "alternatives": alts}


@router.get("/drugs/{drug_id}/history")
async def drug_history(
    drug_id: str,
    days: int = Query(default=30, le=90),
    db: AsyncSession = Depends(get_db),
):
    history = await get_price_history(drug_id, days, db)
    return {"drug_id": drug_id, "days": days, "history": history}
