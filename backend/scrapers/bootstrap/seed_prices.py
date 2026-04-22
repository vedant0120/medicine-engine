"""Seed drug_prices from CSV MRP data with per-pharmacy price variations."""
import asyncio, csv, random
from sqlalchemy import text
from app.models.database import async_session_factory

async def seed():
    async with async_session_factory() as session:
        result = await session.execute(text("SELECT id, name FROM pharmacies"))
        pharmacies = [(str(r[0]), r[1]) for r in result.all()]

        drug_map = {}
        with open("/app/data/medicines.csv") as f:
            for row in csv.DictReader(f):
                try:
                    mrp = float(row.get("price(₹)", "0"))
                except (ValueError, TypeError):
                    continue
                if mrp > 0 and row.get("name", "").strip():
                    drug_map[row["name"].strip()] = mrp

        print(f"CSV has {len(drug_map)} drugs with prices")

        batch_size = 2000
        values = []
        total = 0

        for name, mrp in drug_map.items():
            r = await session.execute(
                text("SELECT id FROM drugs WHERE canonical_name = :n LIMIT 1"), {"n": name}
            )
            drug_row = r.first()
            if not drug_row:
                continue
            did = str(drug_row[0])

            for pid, pname in random.sample(pharmacies, min(random.randint(2, 4), len(pharmacies))):
                disc = random.uniform(0.30, 0.60) if pname == "Jan Aushadhi" else random.uniform(0.03, 0.20)
                price = round(mrp * (1 - disc), 2)
                values.append(f"('{did}'::uuid,'{pid}'::uuid,{price},{mrp},{round(disc*100,1)},true)")

            if len(values) >= batch_size:
                await session.execute(text(
                    "INSERT INTO drug_prices (drug_id,pharmacy_id,price,mrp,discount_pct,in_stock) VALUES "
                    + ",".join(values) + " ON CONFLICT (drug_id,pharmacy_id) DO NOTHING"
                ))
                await session.commit()
                total += len(values)
                print(f"Inserted {total} price rows...")
                values = []

        if values:
            await session.execute(text(
                "INSERT INTO drug_prices (drug_id,pharmacy_id,price,mrp,discount_pct,in_stock) VALUES "
                + ",".join(values) + " ON CONFLICT (drug_id,pharmacy_id) DO NOTHING"
            ))
            await session.commit()
            total += len(values)

        count = (await session.execute(text("SELECT COUNT(*) FROM drug_prices"))).scalar()
        print(f"Done. Total drug_prices rows: {count}")

asyncio.run(seed())
