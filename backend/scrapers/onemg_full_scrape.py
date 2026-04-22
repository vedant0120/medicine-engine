"""1mg.com full-scale price scraper — scrapes all drug sitemaps and ingests incrementally."""
import asyncio
import json
import re
import httpx
from rapidfuzz import process, fuzz
from sqlalchemy import text
from app.models.database import async_session_factory

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"


def extract_product_data(html: str, url: str) -> dict | None:
    price_match = re.search(r'"price":\s*([0-9.]+)', html)
    if not price_match:
        return None
    price = float(price_match.group(1))
    title = re.search(r"<title>Buy\s+(.+?)\s+Online", html)
    if not title:
        title = re.search(r"<title>(.+?):\s*Buy", html)
    name = title.group(1).strip() if title else None
    if not name:
        return None
    mrp_match = re.search(r'"mrp":\s*([0-9.]+)', html)
    mrp = float(mrp_match.group(1)) if mrp_match else price
    return {"name": name, "price": price, "mrp": mrp, "in_stock": True, "source_url": url}


async def scrape_batch(urls: list[str], client: httpx.AsyncClient, concurrency: int = 10, delay: float = 0.5) -> list[dict]:
    results = []
    sem = asyncio.Semaphore(concurrency)

    async def _fetch(url):
        async with sem:
            try:
                resp = await client.get(url, follow_redirects=True, timeout=15)
                if resp.status_code == 200:
                    data = extract_product_data(resp.text, str(resp.url))
                    if data:
                        results.append(data)
            except Exception:
                pass
            await asyncio.sleep(delay)

    tasks = [_fetch(u) for u in urls]
    await asyncio.gather(*tasks)
    return results


async def ingest_batch(items: list[dict], pharmacy_id: str, drug_names: dict, name_list: list):
    if not items:
        return 0
    async with async_session_factory() as session:
        values = []
        history = []
        seen = set()
        for item in items:
            drug_id = drug_names.get(item["name"])
            if not drug_id:
                match = process.extractOne(item["name"], name_list, scorer=fuzz.token_sort_ratio, score_cutoff=80)
                if match:
                    drug_id = drug_names[match[0]]
            if drug_id and drug_id not in seen:
                seen.add(drug_id)
                p, m = item["price"], item["mrp"]
                disc = round((1 - p / m) * 100, 1) if m > 0 and p < m else 0
                url = item["source_url"].replace("'", "''")
                values.append(f"('{drug_id}'::uuid,'{pharmacy_id}'::uuid,{p},{m},{disc},true,'{url}')")
                history.append(f"('{drug_id}'::uuid,'{pharmacy_id}'::uuid,{p},{m})")
        if values:
            await session.execute(text(
                "INSERT INTO drug_prices (drug_id,pharmacy_id,price,mrp,discount_pct,in_stock,source_url) VALUES "
                + ",".join(values)
                + " ON CONFLICT (drug_id,pharmacy_id) DO UPDATE SET price=EXCLUDED.price,mrp=EXCLUDED.mrp,discount_pct=EXCLUDED.discount_pct,in_stock=EXCLUDED.in_stock,source_url=EXCLUDED.source_url,scraped_at=now()"
            ))
            await session.execute(text(
                "INSERT INTO price_history (drug_id,pharmacy_id,price,mrp) VALUES " + ",".join(history)
            ))
            await session.commit()
        return len(values)


async def run_full():
    """Scrape all 77 drug sitemaps from 1mg and ingest incrementally."""
    # Load drug names for matching
    async with async_session_factory() as session:
        result = await session.execute(text("SELECT id::text, canonical_name FROM drugs"))
        drug_names = {row[1]: row[0] for row in result.all()}
        result = await session.execute(text("SELECT id::text FROM pharmacies WHERE LOWER(name) = '1mg'"))
        pharmacy_id = result.scalar()
    name_list = list(drug_names.keys())
    print(f"Loaded {len(name_list)} drug names, pharmacy_id={pharmacy_id}")

    # Get all sitemap URLs
    async with httpx.AsyncClient(headers={"User-Agent": UA}) as client:
        resp = await client.get("https://www.1mg.com/sitemap.xml")
        sitemap_urls = re.findall(r"https://www\.1mg\.com/sitemap_drugs_\d+\.xml", resp.text)
    print(f"Found {len(sitemap_urls)} drug sitemaps")

    total_scraped = 0
    total_ingested = 0

    async with httpx.AsyncClient(headers={"User-Agent": UA}, follow_redirects=True) as client:
        for i, sm_url in enumerate(sitemap_urls):
            # Fetch URLs from this sitemap
            resp = await client.get(sm_url)
            urls = re.findall(r"https://www\.1mg\.com/drugs/[^<]+", resp.text)

            # Scrape in sub-batches of 500
            sm_results = []
            for j in range(0, len(urls), 1000):
                batch_urls = urls[j:j+1000]
                batch_results = await scrape_batch(batch_urls, client, concurrency=30, delay=0.1)
                sm_results.extend(batch_results)

            # Ingest this sitemap's results
            ingested = await ingest_batch(sm_results, pharmacy_id, drug_names, name_list)
            total_scraped += len(sm_results)
            total_ingested += ingested
            print(f"[{i+1}/{len(sitemap_urls)}] {sm_url.split('_')[-1]}: scraped={len(sm_results)}/{len(urls)}, ingested={ingested}, total={total_ingested}")

    print(f"\nDone! Total scraped: {total_scraped}, Total ingested: {total_ingested}")


if __name__ == "__main__":
    asyncio.run(run_full())
