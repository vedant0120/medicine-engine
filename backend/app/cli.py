"""CLI for bootstrap and management commands."""
import asyncio
import logging

import click

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)


@click.group()
def cli():
    """Medicine Price Comparison Engine CLI."""
    pass


@cli.command()
@click.option("--all", "index_all", is_flag=True, help="Full re-index from PostgreSQL to Typesense")
def index(index_all: bool):
    """Index drugs into Typesense."""
    asyncio.run(_index(index_all))


async def _index(index_all: bool):
    from sqlalchemy import text
    from app.models.database import async_session_factory
    from app.utils.typesense_sync import get_typesense_client, ensure_collection, sync_drugs_to_typesense

    client = get_typesense_client()
    ensure_collection(client)

    if index_all:
        async with async_session_factory() as session:
            result = await session.execute(text("""
                SELECT d.id::text, d.canonical_name, d.brand_name, d.salt_composition,
                       d.dosage_form, d.strength, d.manufacturer, d.is_generic,
                       d.dpco_scheduled, d.updated_at,
                       MIN(dp.price) as lowest_price,
                       COUNT(dp.id) as pharmacy_count
                FROM drugs d
                LEFT JOIN drug_prices dp ON d.id = dp.drug_id
                GROUP BY d.id
            """))
            rows = result.fetchall()

        documents = []
        for r in rows:
            doc = {
                "id": r[0],
                "canonical_name": r[1] or "",
                "brand_name": r[2] or "",
                "salt_composition": r[3] or "",
                "dosage_form": r[4] or "",
                "strength": r[5] or "",
                "manufacturer": r[6] or "",
                "is_generic": bool(r[7]),
                "dpco_scheduled": bool(r[8]),
                "updated_at": int(r[9].timestamp()) if r[9] else 0,
            }
            if r[10] is not None:
                doc["lowest_price"] = float(r[10])
            if r[11]:
                doc["pharmacy_count"] = int(r[11])
            documents.append(doc)

        # Batch sync in chunks of 1000
        total = 0
        for i in range(0, len(documents), 1000):
            batch = documents[i:i + 1000]
            total += sync_drugs_to_typesense(client, batch)
        logger.info("Indexed %d drugs into Typesense", total)


@cli.command()
@click.option("--csv", "csv_path", help="Path to Indian Medicine Dataset CSV")
@click.option("--nppa", "nppa_path", help="Path to NPPA ceiling prices CSV")
@click.option("--pharmacies", is_flag=True, help="Seed pharmacy records")
def bootstrap(csv_path: str | None, nppa_path: str | None, pharmacies: bool):
    """Bootstrap the drug database from CSV files."""
    asyncio.run(_bootstrap(csv_path, nppa_path, pharmacies))


async def _bootstrap(csv_path: str | None, nppa_path: str | None, pharmacies: bool):
    from sqlalchemy import text
    from app.models.database import async_session_factory

    if csv_path:
        from scrapers.bootstrap.load_csv import load_csv
        df = load_csv(csv_path)
        logger.info("Inserting %d drugs...", len(df))

        async with async_session_factory() as session:
            batch_size = 5000
            inserted = 0
            for i in range(0, len(df), batch_size):
                batch = df.iloc[i:i + batch_size]
                for _, row in batch.iterrows():
                    await session.execute(
                        text("""
                            INSERT INTO drugs (canonical_name, brand_name, salt_composition,
                                             dosage_form, strength, manufacturer, is_generic)
                            VALUES (:name, :brand, :salt, :form, :strength, :mfr, :generic)
                            ON CONFLICT DO NOTHING
                        """),
                        {
                            "name": row["name"],
                            "brand": row.get("name"),
                            "salt": row.get("salt_composition"),
                            "form": row.get("dosage_form", "other"),
                            "strength": row.get("strength"),
                            "mfr": row.get("manufacturer"),
                            "generic": bool(row.get("is_generic", False)),
                        },
                    )
                await session.commit()
                inserted += len(batch)
                logger.info("Loaded %d/%d drugs...", inserted, len(df))

        logger.info("Drug bootstrap complete: %d rows processed", len(df))

    if nppa_path:
        from scrapers.bootstrap.load_nppa import load_nppa_csv, match_nppa_to_drugs
        nppa_df = load_nppa_csv(nppa_path)

        async with async_session_factory() as session:
            result = await session.execute(text("SELECT canonical_name FROM drugs"))
            drug_names = [r[0] for r in result.fetchall()]

        matches = match_nppa_to_drugs(nppa_df, drug_names)

        async with async_session_factory() as session:
            updated = 0
            for m in matches:
                if m["matched_name"]:
                    await session.execute(
                        text("""
                            UPDATE drugs SET dpco_scheduled = true, nppa_ceiling_price = :price
                            WHERE canonical_name = :name
                        """),
                        {"price": m["ceiling_price"], "name": m["matched_name"]},
                    )
                    updated += 1
            await session.commit()
            logger.info("NPPA update complete: %d drugs flagged as DPCO-scheduled", updated)

    if pharmacies:
        from scrapers.bootstrap.seed_pharmacies import PHARMACIES

        async with async_session_factory() as session:
            for p in PHARMACIES:
                await session.execute(
                    text("""
                        INSERT INTO pharmacies (name, type, website_url, is_active)
                        VALUES (:name, :type, :url, :active)
                        ON CONFLICT (name) DO NOTHING
                    """),
                    {"name": p["name"], "type": p["type"], "url": p["website_url"], "active": p["is_active"]},
                )
            await session.commit()
            logger.info("Seeded %d pharmacies", len(PHARMACIES))


if __name__ == "__main__":
    cli()
