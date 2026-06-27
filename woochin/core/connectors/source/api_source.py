"""منبع استخراج مبتنی بر REST API ووکامرس (روش ترجیحی).

با ``consumer_key`` / ``consumer_secret`` به ``/wp-json/wc/v3/products`` متصل
می‌شود، تمام صفحات را می‌پیماید و برای محصولات variable، تنوع‌ها را از
endpoint جداگانه واکشی می‌کند.
"""

from __future__ import annotations

import logging
from collections.abc import Iterator
from typing import Any

from woochin.config import constants
from woochin.core.models import Product, ProductType

from ..base import (
    ConnectionResult,
    ConnectorError,
    ProgressCallback,
    SourceConnector,
)
from ..woo_http import WooHttpClient
from .normalizer import normalize_api_product

_log = logging.getLogger("woochin.source.api")


class ApiSource(SourceConnector):
    """استخراج محصولات از طریق REST API ووکامرس."""

    name = "api"

    def __init__(
        self,
        client: WooHttpClient,
        *,
        per_page: int = constants.DEFAULT_PER_PAGE,
        fetch_variations: bool = True,
    ) -> None:
        self._client = client
        self._per_page = max(1, min(per_page, constants.MAX_PER_PAGE))
        self._fetch_variations = fetch_variations

    @classmethod
    def from_credentials(
        cls,
        base_url: str,
        consumer_key: str,
        consumer_secret: str,
        *,
        per_page: int = constants.DEFAULT_PER_PAGE,
        fetch_variations: bool = True,
        **client_kwargs: Any,
    ) -> "ApiSource":
        """ساخت منبع API مستقیماً از اعتبارنامه‌ها."""
        client = WooHttpClient(base_url, consumer_key, consumer_secret, **client_kwargs)
        return cls(client, per_page=per_page, fetch_variations=fetch_variations)

    # ── تست اتصال ───────────────────────────────────────────────
    def test_connection(self) -> ConnectionResult:
        try:
            response = self._client.request("GET", "products", params={"per_page": 1})
        except ConnectorError as exc:
            return ConnectionResult(ok=False, message=exc.user_message, details={"detail": exc.detail})
        total = response.headers.get(constants.HEADER_TOTAL, "?")
        return ConnectionResult(
            ok=True,
            message="اتصال موفق بود. REST API ووکامرس پاسخ داد.",
            details={"total_products": total},
        )

    # ── شمارش ───────────────────────────────────────────────────
    def count_products(self, filters: Any) -> int | None:
        params = self._build_params(filters, page=1)
        params["per_page"] = 1
        try:
            response = self._client.request("GET", "products", params=params)
        except ConnectorError:
            return None
        total = response.headers.get(constants.HEADER_TOTAL)
        try:
            count = int(total) if total is not None else None
        except ValueError:
            count = None
        if count is not None and filters is not None and getattr(filters, "limit", None):
            return min(count, filters.limit)
        return count

    # ── پیمایش محصولات ──────────────────────────────────────────
    def iter_products(
        self,
        filters: Any,
        progress: ProgressCallback | None = None,
    ) -> Iterator[Product]:
        total = self.count_products(filters)
        limit = getattr(filters, "limit", None)
        emitted = 0
        page = 1

        while True:
            params = self._build_params(filters, page=page)
            response = self._client.request("GET", "products", params=params)
            batch: list[dict[str, Any]] = response.json()
            if not batch:
                break

            for raw in batch:
                variations = self._fetch_variations_for(raw)
                product = normalize_api_product(raw, variations)
                emitted += 1
                if progress is not None:
                    progress(emitted, total, f"واکشی: {product.name or product.sku or product.source_id}")
                yield product
                if limit and emitted >= limit:
                    return

            # صفحهٔ آخر؟
            total_pages = response.headers.get(constants.HEADER_TOTAL_PAGES)
            if total_pages and total_pages.isdigit() and page >= int(total_pages):
                break
            if len(batch) < self._per_page:
                break
            page += 1

    def _fetch_variations_for(self, raw: dict[str, Any]) -> list[dict[str, Any]]:
        """واکشی همهٔ تنوع‌های یک محصول variable (با صفحه‌بندی)."""
        if not self._fetch_variations:
            return []
        if raw.get("type") != ProductType.VARIABLE.value:
            return []
        product_id = raw.get("id")
        if not product_id:
            return []

        variations: list[dict[str, Any]] = []
        page = 1
        while True:
            data = self._client.get_json(
                f"products/{product_id}/variations",
                params={"per_page": self._per_page, "page": page},
            )
            if not data:
                break
            variations.extend(data)
            if len(data) < self._per_page:
                break
            page += 1
        return variations

    def _build_params(self, filters: Any, *, page: int) -> dict[str, Any]:
        """تبدیل ``ExtractionFilters`` به پارامترهای کوئری ووکامرس."""
        params: dict[str, Any] = {"per_page": self._per_page, "page": page}
        if filters is None:
            return params

        if getattr(filters, "status", None):
            params["status"] = filters.status
        else:
            params["status"] = "any"
        if getattr(filters, "category_id", None):
            params["category"] = filters.category_id
        if getattr(filters, "min_price", None) is not None:
            params["min_price"] = filters.min_price
        if getattr(filters, "max_price", None) is not None:
            params["max_price"] = filters.max_price
        if getattr(filters, "stock_status", None):
            params["stock_status"] = filters.stock_status
        if getattr(filters, "search", None):
            params["search"] = filters.search
        return params

    def close(self) -> None:
        self._client.close()
