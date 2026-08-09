"""Normalize raw fields and validate against the record schema."""
import re

from pydantic import BaseModel, HttpUrl, ValidationError, field_validator


class BookRecord(BaseModel):
    title: str
    product_url: HttpUrl
    price_text: str
    price_gbp: float
    availability_text: str
    rating_text: str | None
    description: str | None
    source_page: HttpUrl
    fetched_at: str

    @field_validator("price_gbp")
    @classmethod
    def price_must_be_positive(cls, v: float) -> float:
        if v <= 0:
            raise ValueError("price_gbp must be positive")
        return v


def normalize_price(price_text: str) -> float:
    """'£51.77' -> 51.77"""
    match = re.search(r"[\d.]+", price_text)
    if not match:
        raise ValueError(f"could not parse price from {price_text!r}")
    return float(match.group())


def normalize_and_validate(raw: dict) -> tuple[dict | None, dict | None]:
    """Returns (valid_record, None) or (None, error_dict)."""
    try:
        price_gbp = normalize_price(raw["price_text"])
        candidate = {**raw, "price_gbp": price_gbp}
        record = BookRecord(**candidate)
        return record.model_dump(mode="json"), None
    except (ValidationError, ValueError, KeyError) as e:
        return None, {"raw": raw, "reason": str(e)}


def dedupe_by_canonical_url(records: list[dict]) -> list[dict]:
    seen = set()
    unique = []
    for r in records:
        url = r["product_url"]
        if url not in seen:
            seen.add(url)
            unique.append(r)
    return unique
