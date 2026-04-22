"""Razorpay subscription management."""
import hmac
import hashlib
import json
import logging

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings

logger = logging.getLogger(__name__)

RAZORPAY_KEY_ID = getattr(settings, "RAZORPAY_KEY_ID", "")
RAZORPAY_KEY_SECRET = getattr(settings, "RAZORPAY_KEY_SECRET", "")
RAZORPAY_WEBHOOK_SECRET = getattr(settings, "RAZORPAY_WEBHOOK_SECRET", "")

PLAN_MAP = {
    "plus": getattr(settings, "RAZORPAY_PLUS_PLAN_ID", "plan_plus"),
    "family": getattr(settings, "RAZORPAY_FAMILY_PLAN_ID", "plan_family"),
}


def verify_webhook_signature(body: bytes, signature: str) -> bool:
    expected = hmac.new(
        RAZORPAY_WEBHOOK_SECRET.encode(), body, hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature)


async def handle_webhook_event(event: str, subscription_data: dict, session: AsyncSession) -> None:
    rzp_sub_id = subscription_data.get("id", "")

    result = await session.execute(
        text("SELECT id::text, user_id::text, tier FROM razorpay_subscriptions WHERE razorpay_subscription_id = :rid"),
        {"rid": rzp_sub_id},
    )
    sub = result.mappings().first()
    if not sub:
        logger.warning("Unknown subscription: %s", rzp_sub_id)
        return

    if event == "subscription.activated":
        await session.execute(
            text("UPDATE razorpay_subscriptions SET status = 'active' WHERE razorpay_subscription_id = :rid"),
            {"rid": rzp_sub_id},
        )
        await session.execute(
            text("UPDATE users SET subscription_tier = :tier, subscription_expiry = now() + interval '30 days' WHERE id = :uid::uuid"),
            {"tier": sub["tier"], "uid": sub["user_id"]},
        )
    elif event == "subscription.charged":
        await session.execute(
            text("UPDATE users SET subscription_expiry = subscription_expiry + interval '30 days' WHERE id = :uid::uuid"),
            {"uid": sub["user_id"]},
        )
    elif event == "subscription.cancelled":
        await session.execute(
            text("UPDATE razorpay_subscriptions SET status = 'cancelled' WHERE razorpay_subscription_id = :rid"),
            {"rid": rzp_sub_id},
        )
    elif event in ("subscription.halted", "subscription.paused", "subscription.resumed", "subscription.authenticated"):
        status = event.split(".")[-1]
        await session.execute(
            text("UPDATE razorpay_subscriptions SET status = :status WHERE razorpay_subscription_id = :rid"),
            {"status": status, "rid": rzp_sub_id},
        )

    await session.commit()
