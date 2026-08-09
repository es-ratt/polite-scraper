"""Orchestrates the full pipeline: crawl -> extract -> normalize -> validate -> store -> report."""
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from crawl import discover_book_urls
from extract import extract_book
from fetch import FetchError
from validate import normalize_and_validate, dedupe_by_canonical_url

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "output"

# Set to True to add one fake URL and prove Stage 5 (one bad page doesn't kill the run)
INJECT_FAKE_URL_FOR_TESTING = False


def main():
    start = time.monotonic()
    started_at = datetime.now(timezone.utc).isoformat()
    OUTPUT_DIR.mkdir(exist_ok=True)

    book_urls, catalogue_pages = discover_book_urls()

    if INJECT_FAKE_URL_FOR_TESTING:
        book_urls.append("https://books.toscrape.com/catalogue/this-book-does-not-exist_9999/index.html")

    valid_records = []
    errors = []
    failed_pages = 0
    cache_hits_before = _count_cache_files()

    for url in book_urls:
        source_page = catalogue_pages[0]  # simplification: report which catalogue run this came from
        try:
            raw = extract_book(url, source_page)
        except FetchError as e:
            print(f"FAILED PAGE: {e.url} ({e.reason})")
            failed_pages += 1
            errors.append({"url": url, "reason": e.reason, "stage": "fetch"})
            continue
        except Exception as e:
            print(f"FAILED PAGE (parse): {url} ({e})")
            failed_pages += 1
            errors.append({"url": url, "reason": str(e), "stage": "extract"})
            continue

        record, error = normalize_and_validate(raw)
        if error:
            errors.append(error)
        else:
            valid_records.append(record)

    valid_records = dedupe_by_canonical_url(valid_records)
    cache_hits_after = _count_cache_files()

    (OUTPUT_DIR / "books.json").write_text(json.dumps(valid_records, indent=2))
    (OUTPUT_DIR / "errors.json").write_text(json.dumps(errors, indent=2))

    duration = round(time.monotonic() - start, 2)
    report = {
        "started_at": started_at,
        "duration_seconds": duration,
        "catalogue_pages_fetched": len(catalogue_pages),
        "book_urls_discovered": len(book_urls),
        "valid_records": len(valid_records),
        "invalid_records": len(errors),
        "failed_pages": failed_pages,
        "cache_files_present": cache_hits_after,
    }
    (OUTPUT_DIR / "run-report.json").write_text(json.dumps(report, indent=2))

    print("\n--- RUN REPORT ---")
    print(json.dumps(report, indent=2))


def _count_cache_files() -> int:
    cache_dir = Path(__file__).resolve().parent.parent / "cache"
    return len(list(cache_dir.glob("*.html"))) if cache_dir.exists() else 0


if __name__ == "__main__":
    main()
