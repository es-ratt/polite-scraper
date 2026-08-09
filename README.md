# Polite Scraper

A small, checkpointed scraping pipeline for [Books to Scrape](https://books.toscrape.com/) — a public sandbox built specifically for practicing web scraping. It fetches 3 catalogue pages, visits all 60 linked book pages, and turns the messy HTML into clean, schema-validated JSON — politely, and without crashing on a broken page.

## Contents

- [Target classification](#target-classification)
- [Quick start](#quick-start)
- [Record schema](#record-schema)
- [Politeness rules](#politeness-rules)
- [Pipeline stages](#pipeline-stages)
- [Testing](#testing)
- [Sample run report](#sample-run-report)
- [Ethics note](#ethics-note)
- [Known limitation](#known-limitation)

## Target classification

| | |
|---|---|
| **Site** | books.toscrape.com |
| **Why this site** | Explicitly a scraping sandbox — its homepage states "We love being scraped!" |
| **Scope** | First 3 catalogue pages only, plus the 60 book pages linked from them |
| **Data collected** | Title, product URL, price, availability, star rating, description, source page, fetch timestamp |
| **robots.txt** | Returns 404 — no robots file found. A missing file isn't permission by itself; permission here comes from the site's stated purpose as a public sandbox |

This project is appropriate here because the target explicitly invites scraping, scope is small and bounded (3 pages / 60 books), and no login, paywall, or rate-sensitive endpoint is touched.

**I will not reuse this code on another site without checking its rules and terms first.**

## Quick start

Lane: **Python 3.10+** (`requests`, `BeautifulSoup4`, `pydantic`)

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python3 src/main.py
```

Produces:
- `output/books.json` — 60 validated, unique records
- `output/errors.json` — records that failed schema validation, with reasons
- `output/run-report.json` — counts, cache hits, failures, duration

Re-running is safe: reads from `cache/` for already-fetched pages, always writes the same 60 records (idempotent).

## Record schema

```json
{
  "title": "string",
  "product_url": "string (canonical, absolute URL)",
  "price_text": "string, raw — e.g. '£51.77'",
  "price_gbp": "number — e.g. 51.77",
  "availability_text": "string",
  "rating_text": "string — e.g. 'Three'",
  "description": "string or null",
  "source_page": "string, absolute URL of the catalogue page it was found on",
  "fetched_at": "ISO 8601 timestamp"
}
```

## Politeness rules

- Identifying user-agent: `FlyRankInternshipA9/1.0 (+https://github.com/es-ratt/polite-scraper)`
- 8-second timeout on every real request
- Minimum 500ms delay between real (non-cached) requests
- Status code checked before parsing — only `200` counts as success
- Every page is cached to `cache/` after first fetch; dev and re-runs read from cache instead of hitting the site again
- One retry on timeout or 5xx; never retries a 404 or 403

## Pipeline stages

| Stage | What it does | Module |
|---|---|---|
| 0 | Classify the target, check robots.txt | *(this README)* |
| 1 | Fetch + cache HTML politely | `src/fetch.py` |
| 2 | Discover 3 catalogue pages, dedupe 60 book links | `src/crawl.py` |
| 3 | Extract 8 raw fields per book | `src/extract.py` |
| 4 | Normalize price, validate against schema | `src/validate.py` |
| 5 | Survive broken pages, write the run report | `src/main.py` |
| 6 | This README + sample run report | — |

## Testing

7 unit tests, no network required — run against saved HTML fixtures in `tests/fixtures/`:

```bash
python3 tests/test_pipeline.py
```

Covers: price normalization, relative→absolute URLs, missing-description handling, duplicate URL removal, malformed-price error handling, and one-bad-page survival.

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

With a deliberately broken URL injected (`INJECT_FAKE_URL_FOR_TESTING = True` in `src/main.py`), `failed_pages` becomes `1` and `valid_records` stays at 60.

## Ethics note

I only scrape sites that explicitly permit it, like this sandbox, or where I've checked the terms and robots rules first. I prefer an official API when one exists. I never bypass logins, paywalls, or explicit blocks, and I only collect the data actually needed for the task.

## Known limitation

This project only handles static HTML — no headless browser is used, since all book data is present in the raw server response (confirmed by inspecting the page source; no client-side rendering is needed to see prices or titles).
