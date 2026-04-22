"""Razorpay webhook handler."""
import json

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db
from app.services.subscription_service import verify_webhook_signature, handle_webhook_event

router = APIRouter(prefix="/api/v1", tags=["webhooks"])


@router.post("/webhooks/razorpay")
async def razorpay_webhook(request: Request, db: AsyncSession = Depends(get_db)):
    body = await request.body()
    signature = request.headers.get("X-Razorpay-Signature", "")

    if not verify_webhook_signature(body, signature):
        raise HTTPException(status_code=400, detail="Invalid signature")

    payload = json.loads(body)
    event = payload.get("event", "")
    subscription_data = payload.get("payload", {}).get("subscription", {}).get("entity", {})

    await handle_webhook_event(event, subscription_data, db)
    return {"status": "ok"}
