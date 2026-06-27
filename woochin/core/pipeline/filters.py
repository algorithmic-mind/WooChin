"""فیلترهای استخراج.

برای منبع API، این فیلترها به پارامترهای کوئری ووکامرس ترجمه می‌شوند (فیلتر
سمت سرور). برای منبع Scraper که فیلتر سمت سرور ندارد، متد ``matches`` فیلتر
سمت کلاینت را اعمال می‌کند.
"""

from __future__ import annotations

from dataclasses import dataclass

from woochin.core.models import Product


def _to_float(value: str) -> float | None:
    try:
        return float(value) if value not in ("", None) else None
    except (TypeError, ValueError):
        return None


@dataclass
class ExtractionFilters:
    """معیارهای محدودکردن محصولات استخراج‌شده."""

    category_id: int | None = None          # برای API (شناسهٔ دستهٔ ووکامرس)
    category_slug: str | None = None         # برای فیلتر سمت کلاینت (اسکرپر)
    min_price: float | None = None
    max_price: float | None = None
    stock_status: str | None = None          # instock | outofstock | onbackorder
    status: str | None = None                # publish | draft | any
    search: str | None = None
    limit: int | None = None

    def matches(self, product: Product) -> bool:
        """آیا محصول با فیلترها سازگار است؟ (فیلتر سمت کلاینت)."""
        # قیمت
        price = _to_float(product.effective_price)
        if price is not None:
            if self.min_price is not None and price < self.min_price:
                return False
            if self.max_price is not None and price > self.max_price:
                return False

        # وضعیت موجودی
        if self.stock_status and product.stock_status.value != self.stock_status:
            return False

        # وضعیت انتشار
        if self.status and self.status != "any" and product.status.value != self.status:
            return False

        # دسته (بر اساس اسلاگ یا نام)
        if self.category_slug:
            needle = self.category_slug.strip().lower()
            cat_keys = {c.key() for c in product.categories} | {
                c.name.strip().lower() for c in product.categories
            }
            if not any(needle in key for key in cat_keys):
                return False

        # جست‌وجوی متنی
        if self.search and self.search.strip().lower() not in product.name.lower():
            return False

        return True
