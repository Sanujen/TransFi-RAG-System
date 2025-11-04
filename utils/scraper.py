import re
import aiohttp
from bs4 import BeautifulSoup
import asyncio

async def fetch(session, url):
    """Fetch HTML asynchronously with error handling."""
    try:
        async with session.get(url, timeout=20) as resp:
            if resp.status == 200:
                return await resp.text()
            else:
                print(f"[WARN] Failed to fetch {url} ({resp.status})")
                return None
    except Exception as e:
        print(f"[ERROR] {url}: {e}")
        return None


async def scrape_all(base_url):
    """Scrape product/solution pages concurrently from TransFi site."""
    pages_scraped, failed_pages = [], []
    async with aiohttp.ClientSession() as session:
        main_html = await fetch(session, base_url)
        if not main_html:
            raise RuntimeError("Failed to fetch main page")

        soup = BeautifulSoup(main_html, "lxml")
        # Collect internal links
        links = [
            a["href"] for a in soup.find_all("a", href=True)
            if "products" in a["href"] or "solutions" in a["href"]
        ]
        links = list(set([l if l.startswith("http") else base_url.rstrip("/") + l for l in links]))

        print(f"[INFO] Found {len(links)} candidate pages")

        tasks = [fetch(session, url) for url in links]
        results = await asyncio.gather(*tasks)

        for url, html in zip(links, results):
            if html:
                pages_scraped.append((url, html))
            else:
                failed_pages.append(url)

    return pages_scraped, failed_pages
