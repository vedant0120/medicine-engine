"""Pharmacy locator — Google Maps Places API integration."""
import logging

import httpx

from app.config import settings
from app.utils.cache import cached

logger = logging.getLogger(__name__)

GOOGLE_MAPS_API_KEY = getattr(settings, "GOOGLE_MAPS_API_KEY", None)


@cached(prefix="pharmacies", ttl=3600)
async def find_nearby_pharmacies(lat: float, lng: float, radius: int = 5000) -> list[dict]:
    """Find nearby pharmacies using Google Maps Places API."""
    if not GOOGLE_MAPS_API_KEY:
        logger.warning("GOOGLE_MAPS_API_KEY not set — returning empty results")
        return []

    url = "https://maps.googleapis.com/maps/api/place/nearbysearch/json"
    params = {
        "location": f"{lat},{lng}",
        "radius": radius,
        "type": "pharmacy",
        "key": GOOGLE_MAPS_API_KEY,
    }

    try:
        async with httpx.AsyncClient() as client:
            resp = await client.get(url, params=params, timeout=10)
            data = resp.json()

        return [
            {
                "name": p.get("name"),
                "address": p.get("vicinity"),
                "lat": p["geometry"]["location"]["lat"],
                "lng": p["geometry"]["location"]["lng"],
                "rating": p.get("rating"),
                "open_now": p.get("opening_hours", {}).get("open_now"),
                "place_id": p.get("place_id"),
                "type": "offline",
            }
            for p in data.get("results", [])
        ]
    except Exception as e:
        logger.error("Google Maps API error: %s", e)
        return []
