"""Notification dispatch — email (Resend) + PWA push (pywebpush)."""
import json
import logging

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

RESEND_API_KEY = getattr(settings, "RESEND_API_KEY", "")


async def send_email(to: str, subject: str, html: str) -> bool:
    if not RESEND_API_KEY:
        logger.warning("RESEND_API_KEY not set — skipping email to %s", to)
        return False
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                "https://api.resend.com/emails",
                headers={"Authorization": f"Bearer {RESEND_API_KEY}"},
                json={"from": "MedCompare <alerts@medcompare.in>", "to": [to], "subject": subject, "html": html},
                timeout=10,
            )
            return resp.status_code == 200
    except Exception as e:
        logger.error("Email send failed: %s", e)
        return False


async def send_push(subscription_info: dict, title: str, body: str, url: str = "/") -> bool:
    try:
        from pywebpush import webpush, WebPushException
        vapid_private = getattr(settings, "VAPID_PRIVATE_KEY", "")
        vapid_email = getattr(settings, "VAPID_EMAIL", "")
        if not vapid_private:
            logger.warning("VAPID_PRIVATE_KEY not set — skipping push")
            return False

        webpush(
            subscription_info=subscription_info,
            data=json.dumps({"title": title, "body": body, "url": url}),
            vapid_private_key=vapid_private,
            vapid_claims={"sub": f"mailto:{vapid_email}"},
        )
        return True
    except Exception as e:
        logger.error("Push send failed: %s", e)
        return False
