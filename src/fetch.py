"""Polite HTTP fetching with caching, timeouts, and retries."""
import hashlib
import time
from pathlib import Path

import requests

USER_AGENT = "FlyRankInternshipA9/1.0 (+https://github.com/es-ratt/polite-scraper)"
TIMEOUT_SECONDS = 8
MIN_DELAY_SECONDS = 0.5
CACHE_DIR = Path(__file__).resolve().parent.parent / "cache"

_last_request_time = 0.0


def _cache_path_for(url: str) -> Path:
    digest = hashlib.sha256(url.encode()).hexdigest()[:16]
    safe_name = url.rstrip("/").split("/")[-1] or "index"
    return CACHE_DIR / f"{safe_name}-{digest}.html"


def fetch(url: str, cache_name: str | None = None) -> tuple[str, bool]:
    """Fetch a URL, using the cache if available.

    Returns (html, was_cache_hit).
    Raises FetchError on failure after retry.
    """
    global _last_request_time
    CACHE_DIR.mkdir(exist_ok=True)
    cache_path = CACHE_DIR / cache_name if cache_name else _cache_path_for(url)

    if cache_path.exists():
        print(f"CACHE HIT {url} ({cache_path.stat().st_size} bytes)")
        return cache_path.read_text(encoding="utf-8"), True

    html = _fetch_with_retry(url)
    cache_path.write_text(html, encoding="utf-8")
    print(f"FETCH {url} ({len(html)} bytes)")
    return html, False


class FetchError(Exception):
    def __init__(self, url: str, reason: str, retryable: bool = False):
        self.url = url
        self.reason = reason
        self.retryable = retryable
        super().__init__(f"{reason}: {url}")


def _fetch_with_retry(url: str) -> str:
    global _last_request_time
    attempt = 0
    while True:
        attempt += 1
        _respect_delay()
        try:
            resp = requests.get(
                url,
                headers={"User-Agent": USER_AGENT},
                timeout=TIMEOUT_SECONDS,
            )
        except requests.exceptions.Timeout:
            if attempt < 2:
                time.sleep(1)
                continue
            raise FetchError(url, "timeout after retry", retryable=True)
        except requests.exceptions.RequestException as e:
            raise FetchError(url, f"request failed: {e}", retryable=False)

        _last_request_time = time.monotonic()

        if resp.status_code == 200:
            return resp.text
        if resp.status_code == 404:
            raise FetchError(url, "404 not found", retryable=False)
        if resp.status_code == 403:
            raise FetchError(url, "403 forbidden", retryable=False)
        if 500 <= resp.status_code < 600 and attempt < 2:
            time.sleep(1)
            continue
        raise FetchError(url, f"status {resp.status_code}", retryable=False)


def _respect_delay():
    global _last_request_time
    elapsed = time.monotonic() - _last_request_time
    if elapsed < MIN_DELAY_SECONDS:
        time.sleep(MIN_DELAY_SECONDS - elapsed)
