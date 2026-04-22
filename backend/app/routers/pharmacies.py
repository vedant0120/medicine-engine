"""Pharmacy locator endpoint."""
from fastapi import APIRouter, Query

from app.services.pharmacy_service import find_nearby_pharmacies

router = APIRouter(prefix="/api/v1", tags=["pharmacies"])


@router.get("/pharmacies/nearby")
async def nearby_pharmacies(
    lat: float = Query(..., description="Latitude"),
    lng: float = Query(..., description="Longitude"),
    radius: int = Query(5000, le=25000, description="Radius in meters"),
):
    pharmacies = await find_nearby_pharmacies(lat, lng, radius)
    return {"pharmacies": pharmacies}
