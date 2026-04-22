"""Price ingestion service: normalize scraped data → upsert into DB → sync Typesense."""
import json
import logging
from datetime import datetime, timezone

from sqlalchemy import text

from app.services.normalizer_service import NormalizerService

logger = logging.getLogger(__name__)


async def ingest_prices(
    items: list[dict],
    source: str,
    normalizer: NormalizerService,
    session,
    pharmacy_id: str,
) -> dict:
    """Ingest scraped price items into drug_prices and price_history.

    Returns: {ingested: int, failed: int, changed_drug_ids: list[str]}
    """
    ingested = 0
    failed = 0
    changed_drug_ids = []

    for item in items:
        name = item.get("name", "").strip()
        price = item.get("price")
        if not name or price is None:
            failed += 1
            continue

        try:
            result = await normalizer.normalize(
                raw_name=name,
                salt=item.get("salt_composition"),
            )

            if not result.drug_id:
                # Insert as new drug with needs_review=true
                row = await session.execute(
                    text("""
                        INSERT INTO drugs (canonical_name, salt_composition, needs_review)
                        VALUES (:name, :salt, true)
                        RETURNING id::text
                    """),
                    {"name": name, "salt": item.get("salt_composition")},
                )
                result.drug_id = row.scalar_one()

            # Upsert drug_prices
            await session.execute(
                text("""
                    INSERT INTO drug_prices (drug_id, pharmacy_id, price, mrp, in_stock, source_url, normalization_confidence, scraped_at)
                    VALUES (:drug_id::uuid, :pharmacy_id::uuid, :price, :mrp, :in_stock, :url, :confidence, :now)
                    ON CONFLICT (drug_id, pharmacy_id)
                    DO UPDATE SET price = :price, mrp = :mrp, in_stock = :in_stock,
                                  source_url = :url, normalization_confidence = :confidence, scraped_at = :now
                """),
                {
                    "drug_id": result.drug_id,
                    "pharmacy_id": pharmacy_id,
                    "price": price,
                    "mrp": item.get("mrp"),
                    "in_stock": item.get("in_stock", True),
                    "url": item.get("source_url"),
                    "confidence": result.confidence,
                    "now": datetime.now(timezone.utc),
                },
            )

            # Append to price_history
            await session.execute(
                text("""
                    INSERT INTO price_history (drug_id, pharmacy_id, price, mrp, recorded_at)
                    VALUES (:drug_id::uuid, :pharmacy_id::uuid, :price, :mrp, :now)
                """),
                {
                    "drug_id": result.drug_id,
                    "pharmacy_id": pharmacy_id,
                    "price": price,
                    "mrp": item.get("mrp"),
                    "now": datetime.now(timezone.utc),
                },
            )

            changed_drug_ids.append(result.drug_id)
            ingested += 1

            # Create alias if matched
            if result.method in ("fuzzy", "rxnorm", "salt") and result.drug_id:
                await session.execute(
                    text("""
                        INSERT INTO drug_aliases (drug_id, alias_name, source)
                        VALUES (:drug_id::uuid, :alias, :source)
                        ON CONFLICT DO NOTHING
                    """),
                    {"drug_id": result.drug_id, "alias": name, "source": source},
                )

        except Exception as e:
            logger.error("Failed to ingest item '%s': %s", name, e)
            failed += 1

    await session.commit()
    logger.info("Ingestion complete for %s: %d ingested, %d failed", source, ingested, failed)

    return {"ingested": ingested, "failed": failed, "changed_drug_ids": changed_drug_ids}
