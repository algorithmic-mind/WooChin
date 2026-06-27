"""موتور اعمال پروفایل نگاشت روی محصولات.

ورودی یک ``Product`` نرمال‌شده و یک ``MappingProfile`` است؛ خروجی یک ``Product``
جدید (کپی) با تبدیل‌های اعمال‌شده. این کلاس خالص و بدون I/O است تا مستقل تست شود.
"""

from __future__ import annotations

from woochin.core.models import (
    Attribute,
    Category,
    Image,
    Product,
    ProductStatus,
    coerce_enum,
)
from woochin.core.pricing import normalize_price

from .models import MappingAction, MappingProfile


class MappingEngine:
    """اعمال یک پروفایل نگاشت روی محصولات."""

    def __init__(self, profile: MappingProfile) -> None:
        self.profile = profile
        self._cat_index = {m.source_key: m for m in profile.categories}
        self._attr_index = {m.source_key: m for m in profile.attributes}

    # ── ورودی اصلی ──────────────────────────────────────────────
    def apply(self, product: Product) -> Product:
        """نسخهٔ تبدیل‌شدهٔ محصول را برمی‌گرداند (محصول اصلی تغییر نمی‌کند)."""
        result = product.model_copy(deep=True)
        rules = self.profile.rules

        # نام و SKU
        result.name = f"{rules.name_prefix}{result.name}{rules.name_suffix}"
        if rules.sku_prefix and result.sku:
            result.sku = f"{rules.sku_prefix}{result.sku}"

        # وضعیت
        if rules.status_override:
            result.status = coerce_enum(ProductStatus, rules.status_override, result.status)

        # قیمت‌ها (محصول و تنوع‌ها)
        result.regular_price = self._adjust_price(result.regular_price)
        result.sale_price = self._adjust_price(result.sale_price)
        for variation in result.variations:
            variation.regular_price = self._adjust_price(variation.regular_price)
            variation.sale_price = self._adjust_price(variation.sale_price)

        # دسته‌ها و ویژگی‌ها
        result.categories = self._map_categories(result.categories)
        result.attributes = self._map_attributes(result.attributes)

        # تصاویر
        result.images = self._filter_images(result.images)

        return result

    # ── قیمت ────────────────────────────────────────────────────
    def _adjust_price(self, price: str) -> str:
        clean = normalize_price(price)
        if not clean:
            return ""
        value = float(clean)

        rules = self.profile.rules
        value *= 1 + rules.price_adjust_percent / 100.0
        if rules.price_round and rules.price_round > 0:
            value = round(value / rules.price_round) * rules.price_round

        value = round(value, 2)  # رفع خطای ممیز شناور
        if value == int(value):
            return str(int(value))
        return f"{value:.2f}"

    # ── دسته‌ها ─────────────────────────────────────────────────
    def _map_categories(self, categories: list[Category]) -> list[Category]:
        result: list[Category] = []
        for category in categories:
            mapping = self._cat_index.get(category.key())
            if mapping is None:
                result.append(category)  # بدون قانون → بدون تغییر
                continue
            if mapping.action == MappingAction.SKIP:
                continue
            new = category.model_copy(deep=True)
            if mapping.target_name:
                new.name = mapping.target_name
            new.target_id = mapping.target_id
            result.append(new)
        return result

    # ── ویژگی‌ها ─────────────────────────────────────────────────
    def _map_attributes(self, attributes: list[Attribute]) -> list[Attribute]:
        result: list[Attribute] = []
        for attribute in attributes:
            mapping = self._attr_index.get(attribute.key())
            if mapping is None:
                result.append(attribute)
                continue
            if mapping.action == MappingAction.SKIP:
                continue
            new = attribute.model_copy(deep=True)
            if mapping.target_name:
                new.name = mapping.target_name
            new.target_id = mapping.target_id
            result.append(new)
        return result

    # ── تصاویر ──────────────────────────────────────────────────
    def _filter_images(self, images: list[Image]) -> list[Image]:
        rules = self.profile.rules
        if rules.drop_images:
            return []
        ordered = sorted(images, key=lambda i: i.position)
        if rules.skip_first_image and ordered:
            ordered = ordered[1:]
        # بازچینش position
        for index, image in enumerate(ordered):
            image.position = index
        return ordered
