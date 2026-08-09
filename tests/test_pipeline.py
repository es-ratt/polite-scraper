"""Unit tests using saved fixtures — no network needed."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from bs4 import BeautifulSoup
from urllib.parse import urljoin

from validate import normalize_price, normalize_and_validate, dedupe_by_canonical_url

FIXTURES = Path(__file__).parent / "fixtures"


def parse_book_fields(html: str, url: str, source_page: str) -> dict:
    """Same logic as extract.extract_book, but on pre-loaded HTML (no fetch)."""
    soup = BeautifulSoup(html, "html.parser")
    product = soup.select_one("div.product_main")
    title = product.select_one("h1").get_text(strip=True)
    price_text = product.select_one("p.price_color").get_text(strip=True)
    availability_text = product.select_one("p.availability").get_text(strip=True)
    rating_tag = product.select_one("p.star-rating")
    rating_text = next((c for c in rating_tag.get("class", []) if c != "star-rating"), None)
    desc_heading = soup.find("div", id="product_description")
    description = None
    if desc_heading:
        desc_p = desc_heading.find_next_sibling("p")
        description = desc_p.get_text(strip=True) if desc_p else None
    return {
        "title": title, "product_url": url, "price_text": price_text,
        "availability_text": availability_text, "rating_text": rating_text,
        "description": description, "source_page": source_page,
        "fetched_at": "2026-08-09T10:00:00+00:00",
    }


def test_price_normalization():
    assert normalize_price("£51.77") == 51.77
    assert normalize_price("£13.99") == 13.99


def test_relative_to_absolute_url():
    base = "https://books.toscrape.com/catalogue/page-1.html"
    rel = "a-light-in-the-attic_1000/index.html"
    absolute = urljoin(base, rel)
    assert absolute == "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html"


def test_missing_description_is_null():
    html = (FIXTURES / "book_page_no_description.html").read_text()
    raw = parse_book_fields(html, "https://books.toscrape.com/catalogue/set-me-free_988/index.html",
                             "https://books.toscrape.com/catalogue/page-1.html")
    assert raw["description"] is None
    record, error = normalize_and_validate(raw)
    assert error is None
    assert record["description"] is None


def test_full_record_extraction_and_validation():
    html = (FIXTURES / "book_page.html").read_text()
    raw = parse_book_fields(
        html, "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html",
        "https://books.toscrape.com/catalogue/page-1.html",
    )
    record, error = normalize_and_validate(raw)
    assert error is None
    assert record["title"] == "A Light in the Attic"
    assert record["price_gbp"] == 51.77
    assert record["rating_text"] == "Three"


def test_duplicate_urls_removed():
    a = {"product_url": "https://x.com/a", "title": "A"}
    b = {"product_url": "https://x.com/a", "title": "A-dup"}
    c = {"product_url": "https://x.com/b", "title": "B"}
    result = dedupe_by_canonical_url([a, b, c])
    assert len(result) == 2


def test_malformed_price_raises_and_is_caught_as_error():
    raw = {
        "title": "Broken", "product_url": "https://books.toscrape.com/catalogue/broken/index.html",
        "price_text": "no price here", "availability_text": "In stock",
        "rating_text": "One", "description": None,
        "source_page": "https://books.toscrape.com/catalogue/page-1.html",
        "fetched_at": "2026-08-09T10:00:00+00:00",
    }
    record, error = normalize_and_validate(raw)
    assert record is None
    assert error is not None


def test_one_bad_page_does_not_crash_run():
    """Simulates Stage 5: a FetchError for one URL is caught and logged, not raised."""
    from fetch import FetchError
    errors = []
    valid = []
    urls = ["https://x.com/good1", "https://x.com/bad-fake", "https://x.com/good2"]

    def fake_extract(url):
        if "bad-fake" in url:
            raise FetchError(url, "404 not found", retryable=False)
        return {"title": "ok", "product_url": url}

    for url in urls:
        try:
            raw = fake_extract(url)
            valid.append(raw)
        except FetchError as e:
            errors.append({"url": e.url, "reason": e.reason})

    assert len(valid) == 2
    assert len(errors) == 1
    assert errors[0]["reason"] == "404 not found"


if __name__ == "__main__":
    tests = [f for name, f in list(globals().items()) if name.startswith("test_")]
    passed = 0
    for t in tests:
        t()
        print(f"PASS {t.__name__}")
        passed += 1
    print(f"\n{passed}/{len(tests)} tests passed")
