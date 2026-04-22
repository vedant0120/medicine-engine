"""Ingest scraped prices into drug_prices table using fuzzy matching."""
import asyncio
import json
import sys
from rapidfuzz import process, fuzz
from sqlalchemy import text
from app.models.database import async_session_factory


async def load_drug_names(session) -> dict[str, str]:
    result = await session.execute(text("SELECT id::text, canonical_name FROM drugs"))
    return {row[1]: row[0] for row in result.all()}


async def ingest(json_path: str, source: str):
    with open(json_path) as f:
        items = json.load(f)
    print(f"Loaded {len(items)} items from {json_path}")

    async with async_session_factory() as session:
        # Get pharmacy ID
        result = await session.execute(
            text("SELECT id::text FROM pharmacies WHERE LOWER(name) = :name"),
            {"name": source.lower()},
        )
        row = result.first()
        if not row:
            print(f"Pharmacy '{source}' not found!")
            return
        pharmacy_id = row[0]

        # Load all drug names for fuzzy matching
        drug_names = await load_drug_names(session)
        name_list = list(drug_names.keys())
        print(f"Loaded {len(name_list)} drug names for matching")

        matched = 0
        unmatched = 0
        values = []
        seen_drug_ids = set()

        for item in items:
            name = item["name"]
            price = item["price"]
            mrp = item.get("mrp", price)
            in_stock = item.get("in_stock", True)
            source_url = item.get("source_url", "")

            # Try exact match first
            drug_id = drug_names.get(name)

            # Fuzzy match if no exact
            if not drug_id:
                match = process.extractOne(name, name_list, scorer=fuzz.token_sort_ratio, score_cutoff=80)
                if match:
                    drug_id = drug_names[match[0]]

            if drug_id and drug_id not in seen_drug_ids:
                seen_drug_ids.add(drug_id)
                discount = round((1 - price / mrp) * 100, 1) if mrp and mrp > 0 and price < mrp else 0
                values.append(
                    f"('{drug_id}'::uuid, '{pharmacy_id}'::uuid, {price}, {mrp}, {discount}, {str(in_stock).lower()}, '{source_url.replace(chr(39), chr(39)+chr(39))}')"
                )
                matched += 1
            else:
                unmatched += 1

            if len(values) >= 500:
                await session.execute(text(
                    "INSERT INTO drug_prices (drug_id, pharmacy_id, price, mrp, discount_pct, in_stock, source_url) VALUES "
                    + ",".join(values)
                    + " ON CONFLICT (drug_id, pharmacy_id) DO UPDATE SET price=EXCLUDED.price, mrp=EXCLUDED.mrp, discount_pct=EXCLUDED.discount_pct, in_stock=EXCLUDED.in_stock, source_url=EXCLUDED.source_url, scraped_at=now()"
                ))
                await session.commit()
                print(f"  Ingested batch: {matched} matched, {unmatched} unmatched")
                values = []

        if values:
            await session.execute(text(
                "INSERT INTO drug_prices (drug_id, pharmacy_id, price, mrp, discount_pct, in_stock, source_url) VALUES "
                + ",".join(values)
                + " ON CONFLICT (drug_id, pharmacy_id) DO UPDATE SET price=EXCLUDED.price, mrp=EXCLUDED.mrp, discount_pct=EXCLUDED.discount_pct, in_stock=EXCLUDED.in_stock, source_url=EXCLUDED.source_url, scraped_at=now()"
            ))
            await session.commit()

        print(f"Done! Matched: {matched}, Unmatched: {unmatched}")


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "/app/data/1mg_prices.json"
    source = sys.argv[2] if len(sys.argv) > 2 else "1mg"
    asyncio.run(ingest(path, source))
