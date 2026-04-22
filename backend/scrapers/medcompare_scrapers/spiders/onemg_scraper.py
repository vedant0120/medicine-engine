"""1mg.com price scraper — extracts prices from schema.org Product data embedded in HTML."""
import asyncio
import json
import re
import time
import httpx


UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"


async def fetch_sitemap_urls(sitemap_url: str, client: httpx.AsyncClient) -> list[str]:
    resp = await client.get(sitemap_url)
    return re.findall(r"https://www\.1mg\.com/drugs/[^<]+", resp.text)


async def get_all_drug_urls(client: httpx.AsyncClient, max_sitemaps: int = 77) -> list[str]:
    resp = await client.get("https://www.1mg.com/sitemap.xml")
    sitemap_urls = re.findall(r"https://www\.1mg\.com/sitemap_drugs_\d+\.xml", resp.text)
    sitemap_urls = sitemap_urls[:max_sitemaps]

    all_urls = []
    for i, sm_url in enumerate(sitemap_urls):
        urls = await fetch_sitemap_urls(sm_url, client)
        all_urls.extend(urls)
        if (i + 1) % 10 == 0:
            print(f"  Fetched {i+1}/{len(sitemap_urls)} sitemaps, {len(all_urls)} URLs so far")
    return all_urls


def extract_product_data(html: str, url: str) -> dict | None:
    # Extract from schema.org Product data (works for both drug and OTC pages)
    price_match = re.search(r'"price":\s*([0-9.]+)', html)
    if not price_match:
        return None

    price = float(price_match.group(1))

    # Get name from title tag: "Buy {Name} Online ... | 1mg"
    title = re.search(r"<title>Buy\s+(.+?)\s+Online", html)
    if not title:
        title = re.search(r"<title>(.+?):\s*Buy", html)
    name = title.group(1).strip() if title else None
    if not name:
        return None

    mrp_match = re.search(r'"mrp":\s*([0-9.]+)', html)
    mrp = float(mrp_match.group(1)) if mrp_match else price

    marketer = re.search(r'"marketer":\{[^}]*"name":"([^"]+)"', html)
    avail = re.search(r'"availability":"[^"]*?(InStock|OutOfStock)', html)

    return {
        "name": name,
        "price": price,
        "mrp": mrp,
        "manufacturer": marketer.group(1) if marketer else None,
        "in_stock": "OutOfStock" not in (avail.group(0) if avail else "InStock"),
        "source_url": url,
        "source": "1mg",
    }


async def scrape_page(url: str, client: httpx.AsyncClient) -> dict | None:
    try:
        resp = await client.get(url, follow_redirects=True, timeout=15)
        if resp.status_code != 200:
            return None
        return extract_product_data(resp.text, str(resp.url))
    except Exception:
        return None


async def scrape_batch(urls: list[str], concurrency: int = 5, delay: float = 1.0) -> list[dict]:
    results = []
    sem = asyncio.Semaphore(concurrency)

    async with httpx.AsyncClient(headers={"User-Agent": UA}, follow_redirects=True) as client:
        async def _fetch(url):
            async with sem:
                data = await scrape_page(url, client)
                await asyncio.sleep(delay)
                return data

        tasks = [_fetch(u) for u in urls]
        for i, coro in enumerate(asyncio.as_completed(tasks)):
            result = await coro
            if result:
                results.append(result)
            if (i + 1) % 50 == 0:
                print(f"  Scraped {i+1}/{len(urls)}, got {len(results)} prices")

    return results


async def run(max_urls: int = 500, max_sitemaps: int = 2):
    """Scrape up to max_urls drug pages from 1mg."""
    print(f"1mg Scraper: fetching sitemaps (max {max_sitemaps})...")
    async with httpx.AsyncClient(headers={"User-Agent": UA}) as client:
        urls = await get_all_drug_urls(client, max_sitemaps=max_sitemaps)

    print(f"Found {len(urls)} drug URLs, scraping {min(len(urls), max_urls)}...")
    urls = urls[:max_urls]

    results = await scrape_batch(urls, concurrency=3, delay=2.0)
    print(f"Scraped {len(results)} prices from 1mg")

    # Save to JSON
    with open("/app/data/1mg_prices.json", "w") as f:
        json.dump(results, f, indent=2)
    print(f"Saved to /app/data/1mg_prices.json")
    return results


if __name__ == "__main__":
    asyncio.run(run())
