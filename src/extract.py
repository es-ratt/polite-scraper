"""Extract raw fields from a single book detail page."""
from datetime import datetime, timezone

from bs4 import BeautifulSoup

from fetch import fetch


def extract_book(url: str, source_page: str) -> dict:
    cache_name = url.rstrip("/").split("/")[-2] + ".html"
    html, _ = fetch(url, cache_name=cache_name)
    soup = BeautifulSoup(html, "html.parser")

    product = soup.select_one("div.product_main")
    title = product.select_one("h1").get_text(strip=True)

    price_text = product.select_one("p.price_color").get_text(strip=True)
    availability_text = product.select_one("p.availability").get_text(strip=True)

    rating_tag = product.select_one("p.star-rating")
    rating_text = None
    if rating_tag:
        classes = rating_tag.get("class", [])
        rating_text = next((c for c in classes if c != "star-rating"), None)

    desc_heading = soup.find("div", id="product_description")
    description = None
    if desc_heading:
        desc_p = desc_heading.find_next_sibling("p")
        description = desc_p.get_text(strip=True) if desc_p else None

    return {
        "title": title,
        "product_url": url,
        "price_text": price_text,
        "availability_text": availability_text,
        "rating_text": rating_text,
        "description": description,
        "source_page": source_page,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
    }
