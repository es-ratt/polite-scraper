"""Checkpoint: run twice. First run FETCH+creates file, second CACHE HIT."""
import sys
sys.path.insert(0, "src")
from fetch import fetch

html, was_cached = fetch("https://books.toscrape.com/catalogue/page-1.html", cache_name="catalogue-page-1.html")
print("was_cached:", was_cached, "size:", len(html))
