"""Discover the first 3 catalogue pages and every unique book link on them."""
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from fetch import fetch

BASE_CATALOGUE_URL = "https://books.toscrape.com/catalogue/page-1.html"
MAX_CATALOGUE_PAGES = 3


def discover_book_urls() -> tuple[list[str], list[str]]:
    """Returns (book_urls, catalogue_page_urls), both deduplicated."""
    catalogue_pages: list[str] = []
    book_urls: list[str] = []
    next_url = BASE_CATALOGUE_URL

    while next_url and len(catalogue_pages) < MAX_CATALOGUE_PAGES:
        cache_name = f"catalogue-page-{len(catalogue_pages) + 1}.html"
        html, _ = fetch(next_url, cache_name=cache_name)
        catalogue_pages.append(next_url)
        soup = BeautifulSoup(html, "html.parser")

        for h3 in soup.select("article.product_pod h3 a"):
            href = h3.get("href")
            absolute = urljoin(next_url, href)
            book_urls.append(absolute)

        next_link = soup.select_one("li.next a")
        next_url = urljoin(next_url, next_link.get("href")) if next_link else None

    unique_urls = list(dict.fromkeys(book_urls))  # de-dupe, keep order
    print(
        f"catalogue_pages={len(catalogue_pages)} "
        f"discovered={len(book_urls)} unique_urls={len(unique_urls)}"
    )
    return unique_urls, catalogue_pages
