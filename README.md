# The Polite Scraper

A small, polite scraping pipeline for [Books to Scrape](https://books.toscrape.com/) — a public sandbox built specifically for practicing web scraping.

## Target classification

- **Site:** books.toscrape.com
- **Why this site:** It is explicitly a scraping sandbox. Its homepage states "We love being scraped!" and it exists for exactly this purpose.
- **Scope:** Only the first 3 catalogue pages (`catalogue/page-1.html` to `page-3.html`), and the 60 individual book pages linked from them.
- **Data collected:** Title, product URL, price, availability, star rating, description, source page, and fetch timestamp for each of the 60 books.
- **robots.txt result:** A request to `https://books.toscrape.com/robots.txt` returns a 404 — no robots file found. A missing file is not permission by itself; permission here comes from the site's own stated purpose as a public scraping sandbox.
- This project is appropriate here because the target explicitly invites scraping, the scope is small and bounded (3 pages / 60 books), and no login, paywall, or rate-sensitive endpoint is touched.

**I will not reuse this code on another site without checking its rules and terms first.**

## Lane

Python 3.10+, using `requests`, `BeautifulSoup4`, and `pydantic`.

## Run it

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python3 src/main.py
```

This produces:
- `output/books.json` — 60 validated, unique records
- `output/errors.json` — any records that failed schema validation
- `output/run-report.json` — counts, cache hits, failures, duration

Re-running the command is safe — it reads from `cache/` for already-fetched pages and always writes the same 60 records (idempotent).

## Record schema

```json
{
  "title": "string",
  "product_url": "string (canonical, absolute URL)",
  "price_text": "string, raw e.g. '£51.77'",
  "price_gbp": "number, e.g. 51.77",
  "availability_text": "string",
  "rating_text": "string, e.g. 'Three'",
  "description": "string or null",
  "source_page": "string, absolute URL of the catalogue page it was found on",
  "fetched_at": "ISO 8601 timestamp"
}
```

## Politeness rules

- Identifying user-agent: `FlyRankInternshipA9/1.0 (+https://github.com/es-ratt/polite-scraper)`
- 8-second request timeout on every real request
- Minimum 500ms delay between real (non-cached) requests
- Status code checked before parsing; only `200` is treated as success
- All pages are cached to `cache/` after first fetch — development and re-runs read from cache instead of hitting the site again
- Retries once on timeout or 5xx; never retries a 404 or 403

## Ethics note

I only scrape sites that explicitly permit it, like this sandbox, or where I've checked the terms and robots rules first. I prefer an official API when one exists. I never bypass logins, paywalls, or explicit blocks, and I only collect the data actually needed for the task — not everything available on a page.

## Sample run report

```json
{
  "started_at": "2026-08-09T18:32:10.000000+00:00",
  "duration_seconds": 41.6,
  "catalogue_pages_fetched": 3,
  "book_urls_discovered": 60,
  "valid_records": 60,
  "invalid_records": 0,
  "failed_pages": 0,
  "cache_files_present": 63
}
```

*(Run against a deliberately broken URL, `failed_pages` becomes `1` and `valid_records` stays at 60 — see `INJECT_FAKE_URL_FOR_TESTING` in `src/main.py`.)*

## Testing

7 unit tests cover price normalization, relative-to-absolute URL conversion, missing-description handling, duplicate URL removal, malformed-price error handling, and one-bad-page survival — all run against saved fixtures with no network access:

```bash
python3 tests/test_pipeline.py
```

## Known limitation

This project only handles static HTML — it does not use a headless browser, since all book data on this site is present in the raw server response (confirmed by inspecting the page source directly; no client-side rendering is required to see prices or titles).
