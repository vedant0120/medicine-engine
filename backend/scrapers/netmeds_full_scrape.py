"""Netmeds.com full-scale price scraper — extracts prices from __INITIAL_STATE__ in HTML."""
import asyncio
import re
import time
import html as html_lib
import httpx
from rapidfuzz import process, fuzz
from sqlalchemy import text
from app.models.database import async_session_factory

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"


def clean_netmeds_name(name: str) -> str:
    """Clean Netmeds product name for fuzzy matching against our catalog."""
    # Remove common title suffixes
    name = re.sub(r"\s*:\s*Uses.*$", "", name, flags=re.IGNORECASE)
    name = re.sub(r"\s*-\s*Buy.*$", "", name, flags=re.IGNORECASE)
    name = re.sub(r"\s+Online\s+At\s+.*$", "", name, flags=re.IGNORECASE)
    name = re.sub(r"\s*\|\s*.*$", "", name)
    # Remove pack size suffixes like "10's", "15s", "100ml", "5x10s", "10 Gm"
    name = re.sub(r"\s+\d+[''']?[sx]?\s*$", "", name, flags=re.IGNORECASE)
    name = re.sub(r"\s+\d+\s*(?:ml|gm?|kg|l)\b.*$", "", name, flags=re.IGNORECASE)
    # Title case
    name = name.strip().title()
    return name


# Medicine keywords — if title contains none of these, skip it
MEDICINE_KEYWORDS = {"tablet", "capsule", "syrup", "injection", "drops", "cream", "ointment",
                     "gel", "suspension", "solution", "powder", "inhaler", "spray", "lotion",
                     "mg", "ml", "mcg", "strip", "vial", "ampoule", "sachet", "granules"}


def is_medicine(name: str) -> bool:
    lower = name.lower()
    return any(kw in lower for kw in MEDICINE_KEYWORDS)


def extract_netmeds_data(page_html: str, url: str) -> dict | None:
    title = re.search(r"<title>([^<|]+)", page_html)
    if not title:
        return None
    name = html_lib.unescape(title.group(1).strip())
    if not name or len(name) < 3 or name.startswith("Buy Products") or name == "Netmeds":
        return None
    if not is_medicine(name):
        return None
    name = clean_netmeds_name(name)

    eff = re.search(r'"effective":\{"min":([0-9.]+)', page_html)
    marked = re.search(r'"marked":\{"min":([0-9.]+)', page_html)
    if not eff:
        return None

    price = float(eff.group(1))
    mrp = float(marked.group(1)) if marked else price

    return {"name": name, "price": price, "mrp": mrp, "in_stock": True, "source_url": url}

async def scrape_batch(urls: list[str], client: httpx.AsyncClient, concurrency: int = 15, delay: float = 0.2) -> list[dict]:
    results = []
    sem = asyncio.Semaphore(concurrency)

    async def _fetch(url):
        async with sem:
            try:
                async with client.stream("GET", url, follow_redirects=True, timeout=20) as resp:
                    if resp.status_code != 200:
                        return
                    chunks = []
                    size = 0
                    async for chunk in resp.aiter_bytes(chunk_size=32768):
                        chunks.append(chunk)
                        size += len(chunk)
                        if size >= 200000:
                            break
                    page_html = b"".join(chunks).decode("utf-8", errors="ignore")
                    data = extract_netmeds_data(page_html, url)
                    if data:
                        results.append(data)
            except Exception:
                pass
            await asyncio.sleep(delay)

    await asyncio.gather(*[_fetch(u) for u in urls])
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
                match = process.extractOne(item["name"], name_list, scorer=fuzz.token_sort_ratio, score_cutoff=75)
                if match:
                    drug_id = drug_names[match[0]]
            if drug_id and drug_id not in seen:
                seen.add(drug_id)
                p, m = item["price"], item["mrp"]
                disc = round((1 - p / m) * 100, 1) if m > 0 and p < m else 0
                url = item["source_url"].replace("'", "''")
                values.append(f"('{drug_id}'::uuid,'{pharmacy_id}'::uuid,{p},{m},{disc},{str(item['in_stock']).lower()},'{url}')")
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


async def run_full(max_sitemaps: int = 666):
    async with async_session_factory() as session:
        result = await session.execute(text("SELECT id::text, canonical_name FROM drugs"))
        drug_names = {row[1]: row[0] for row in result.all()}
        result = await session.execute(text("SELECT id::text FROM pharmacies WHERE LOWER(name) = 'netmeds'"))
        pharmacy_id = result.scalar()
    name_list = list(drug_names.keys())
    print(f"Loaded {len(name_list)} drug names, pharmacy_id={pharmacy_id}", flush=True)

    async with httpx.AsyncClient(headers={"User-Agent": UA}) as client:
        resp = await client.get("https://www.netmeds.com/sitemap.xml")
    sitemap_urls = re.findall(r"https://www\.netmeds\.com/sitemap/products/\d+/page\.sitemap\.xml", resp.text)
    sitemap_urls = sitemap_urls[:max_sitemaps]
    print(f"Found {len(sitemap_urls)} product sitemaps", flush=True)

    total_scraped = 0
    total_ingested = 0

    async with httpx.AsyncClient(headers={"User-Agent": UA}, follow_redirects=True, timeout=20) as client:
        for i, sm_url in enumerate(sitemap_urls):
            start = time.time()
            resp = await client.get(sm_url)
            urls = re.findall(r"https://www\.netmeds\.com/product/[^<]+", resp.text)

            results = await scrape_batch(urls, client, concurrency=15, delay=0.2)
            ingested = await ingest_batch(results, pharmacy_id, drug_names, name_list)
            total_scraped += len(results)
            total_ingested += ingested
            elapsed = time.time() - start
            print(f"[{i+1}/{len(sitemap_urls)}] scraped={len(results)}/{len(urls)}, ingested={ingested}, total={total_ingested} ({elapsed:.0f}s)", flush=True)

    print(f"\nDone! Total scraped: {total_scraped}, Total ingested: {total_ingested}", flush=True)


if __name__ == "__main__":
    asyncio.run(run_full())
