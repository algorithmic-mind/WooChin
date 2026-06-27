"""منابع استخراج: REST API و Scraper."""

from __future__ import annotations

from .api_source import ApiSource
from .scraper_source import ScraperSource
from .normalizer import normalize_api_product, normalize_api_variation

__all__ = [
    "ApiSource",
    "ScraperSource",
    "normalize_api_product",
    "normalize_api_variation",
]
