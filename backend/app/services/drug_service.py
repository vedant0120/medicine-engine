"""Drug service — prices, alternatives, price history."""
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


async def get_drug(drug_id: str, session: AsyncSession) -> dict | None:
    result = await session.execute(
        text("""
            SELECT id::text, canonical_name, brand_name, salt_composition, dosage_form,
                   strength, manufacturer, is_generic, dpco_scheduled, nppa_ceiling_price
            FROM drugs WHERE id = CAST(:id AS uuid)
        """),
        {"id": drug_id},
    )
    row = result.mappings().first()
    return dict(row) if row else None


async def get_drug_prices(drug_id: str, session: AsyncSession, limit: int | None = None) -> list[dict]:
    query = """
        SELECT dp.price, dp.mrp, dp.discount_pct, dp.in_stock, dp.source_url, dp.scraped_at,
               p.id::text as pharmacy_id, p.name as pharmacy_name, p.type as pharmacy_type, p.logo_url, p.affiliate_url_tmpl
        FROM drug_prices dp
        JOIN pharmacies p ON dp.pharmacy_id = p.id
        WHERE dp.drug_id = CAST(:drug_id AS uuid)
        ORDER BY dp.price ASC
    """
    if limit:
        query += f" LIMIT {limit}"
    result = await session.execute(text(query), {"drug_id": drug_id})
    return [dict(r) for r in result.mappings().all()]


async def get_alternatives(drug_id: str, session: AsyncSession) -> list[dict]:
    drug = await get_drug(drug_id, session)
    if not drug or not drug.get("salt_composition"):
        return []

    result = await session.execute(
        text("""
            SELECT d.id::text, d.canonical_name, d.manufacturer, d.is_generic,
                   MIN(dp.price) as lowest_price
            FROM drugs d
            LEFT JOIN drug_prices dp ON d.id = dp.drug_id
            WHERE d.salt_composition = :salt AND d.id != CAST(:drug_id AS uuid)
            GROUP BY d.id, d.canonical_name, d.manufacturer, d.is_generic
            ORDER BY lowest_price ASC NULLS LAST
            LIMIT 20
        """),
        {"salt": drug["salt_composition"], "drug_id": drug_id},
    )
    return [dict(r) for r in result.mappings().all()]


async def get_price_history(drug_id: str, days: int, session: AsyncSession) -> list[dict]:
    result = await session.execute(
        text("""
            SELECT pharmacy_id::text, day::text, avg_price, min_price, max_price
            FROM price_history_daily
            WHERE drug_id = CAST(:drug_id AS uuid)
              AND day >= now() - make_interval(days => :days)
            ORDER BY day ASC
        """),
        {"drug_id": drug_id, "days": days},
    )
    rows = result.mappings().all()

    by_pharmacy: dict[str, list] = {}
    for r in rows:
        pid = r["pharmacy_id"]
        if pid not in by_pharmacy:
            by_pharmacy[pid] = []
        by_pharmacy[pid].append({"date": r["day"], "avg_price": float(r["avg_price"])})

    return [{"pharmacy_id": k, "points": v} for k, v in by_pharmacy.items()]
