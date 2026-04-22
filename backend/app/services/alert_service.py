"""Price alert service — CRUD + evaluation + notification dispatch."""
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)


async def create_alert(user_id: str, drug_id: str, target_price: float, channel: str, session: AsyncSession) -> dict:
    result = await session.execute(
        text("""
            INSERT INTO alerts (user_id, drug_id, target_price, channel)
            VALUES (:uid::uuid, :did::uuid, :price, :channel)
            RETURNING id::text, user_id::text, drug_id::text, target_price, channel, is_active, created_at
        """),
        {"uid": user_id, "did": drug_id, "price": target_price, "channel": channel},
    )
    await session.commit()
    return dict(result.mappings().first())


async def get_user_alerts(user_id: str, session: AsyncSession) -> list[dict]:
    result = await session.execute(
        text("""
            SELECT a.id::text, a.drug_id::text, a.target_price, a.channel, a.is_active,
                   a.last_triggered_at, a.created_at, d.canonical_name
            FROM alerts a JOIN drugs d ON a.drug_id = d.id
            WHERE a.user_id = :uid::uuid AND a.is_active = true
            ORDER BY a.created_at DESC
        """),
        {"uid": user_id},
    )
    return [dict(r) for r in result.mappings().all()]


async def delete_alert(alert_id: str, user_id: str, session: AsyncSession) -> bool:
    result = await session.execute(
        text("DELETE FROM alerts WHERE id = :aid::uuid AND user_id = :uid::uuid RETURNING id"),
        {"aid": alert_id, "uid": user_id},
    )
    await session.commit()
    return result.scalar_one_or_none() is not None


async def evaluate_alerts(changed_drug_ids: list[str], session: AsyncSession) -> int:
    """Check if any active alerts are triggered by new prices. Returns count triggered."""
    if not changed_drug_ids:
        return 0

    placeholders = ", ".join(f"'{did}'::uuid" for did in changed_drug_ids)
    result = await session.execute(text(f"""
        SELECT a.id::text, a.user_id::text, a.drug_id::text, a.target_price,
               a.channel, a.last_triggered_at,
               u.email, d.canonical_name
        FROM alerts a
        JOIN users u ON a.user_id = u.id
        JOIN drugs d ON a.drug_id = d.id
        WHERE a.drug_id IN ({placeholders})
          AND a.is_active = true
    """))
    alerts = result.mappings().all()

    triggered = 0
    now = datetime.now(timezone.utc)

    for alert in alerts:
        # Cooldown: skip if triggered within 24 hours
        if alert["last_triggered_at"] and (now - alert["last_triggered_at"]) < timedelta(hours=24):
            continue

        # Get lowest price
        price_result = await session.execute(
            text("SELECT MIN(price) as lowest FROM drug_prices WHERE drug_id = :did::uuid"),
            {"did": alert["drug_id"]},
        )
        lowest = price_result.scalar_one_or_none()

        if lowest is not None and float(lowest) <= float(alert["target_price"]):
            logger.info(
                "Alert triggered: %s is now ₹%s (target: ₹%s) for user %s",
                alert["canonical_name"], lowest, alert["target_price"], alert["email"],
            )
            # TODO: dispatch email/push notification via notification_service
            await session.execute(
                text("UPDATE alerts SET last_triggered_at = :now WHERE id = :aid::uuid"),
                {"now": now, "aid": alert["id"]},
            )
            triggered += 1

    await session.commit()
    return triggered
