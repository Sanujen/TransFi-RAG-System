import os
import re
import argparse
import asyncio
import time
from utils.scraper import scrape_all
from utils.text_processing import clean_html, chunk_text, save_text
from utils.embedding import build_index
from utils.metrics import MetricsLogger

BASE_DIR = "data"
RAW_DIR = os.path.join(BASE_DIR, "raw")
CLEAN_DIR = os.path.join(BASE_DIR, "clean")
INDEX_DIR = os.path.join(BASE_DIR, "index")

async def main(base_url):
    metrics = MetricsLogger()
    os.makedirs(RAW_DIR, exist_ok=True)
    os.makedirs(CLEAN_DIR, exist_ok=True)

    print("=== Starting Async Ingestion ===")

    # Step 1: Scrape
    try:
        base_url = str(base_url)
        pages_scraped, pages_failed = await scrape_all(base_url)
        metrics.pages_scraped = len(pages_scraped)
        metrics.pages_failed = len(pages_failed)
    except Exception as e:
        metrics.errors.append(str(e))
        pages_scraped, pages_failed = [], []

    # Step 2: Clean & Chunk
    all_chunks, metadatas = [], []
    for url, html in pages_scraped:
        slug = re.sub(r'[^a-zA-Z0-9]+', '_', url)
        raw_path = os.path.join(RAW_DIR, f"{slug}.html")
        with open(raw_path, "w", encoding="utf-8") as f:
            f.write(html)

        text = clean_html(html)
        save_text(CLEAN_DIR, slug, text)
        chunks = chunk_text(text)
        all_chunks.extend(chunks)
        metadatas.extend([{"source": url}] * len(chunks))
        metrics.total_chunks += len(chunks)
        metrics.total_tokens += sum(len(c.split()) for c in chunks)

    # Step 3: Embedding + Index
    t0 = time.time()
    build_index(all_chunks, metadatas, INDEX_DIR)
    metrics.indexing_time = time.time() - t0

    metrics.print_summary()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Async-first TransFi RAG Data Ingestion")
    parser.add_argument("--url", type=str, required=True, help="Base URL (e.g., https://www.transfi.com)")
    args = parser.parse_args()
    asyncio.run(main(args.url))
