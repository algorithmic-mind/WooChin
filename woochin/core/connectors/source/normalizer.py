"""نرمال‌سازی دادهٔ خام REST API ووکامرس به مدل یکپارچهٔ ``Product``.

این ماژول عمداً **تابع‌محور و خالص** است (بدون I/O و بدون وضعیت) تا به‌سادگی با
دادهٔ mock تست شود — همان‌طور که الزامات غیرکارکردی خواسته است.
"""

from __future__ import annotations

from typing import Any

from woochin.core.models import (
    Attribute,
    Category,
    Image,
    Product,
    ProductStatus,
    ProductType,
    StockStatus,
    Tag,
    Variation,
    coerce_enum,
)
from woochin.core.pricing import normalize_price


def _as_str(value: Any) -> str:
    """تبدیل امن به رشته (``None`` → رشتهٔ تهی)."""
    return "" if value is None else str(value)


def _as_int(value: Any) -> int | None:
    try:
        return int(value) if value is not None and value != "" else None
    except (TypeError, ValueError):
        return None


def _normalize_categories(raw: list[dict[str, Any]] | None) -> list[Category]:
    result: list[Category] = []
    for item in raw or []:
        result.append(
            Category(
                name=_as_str(item.get("name")),
                slug=_as_str(item.get("slug")),
                source_id=_as_int(item.get("id")),
                parent=_as_str(item.get("parent")) or None,
            )
        )
    return result


def _normalize_tags(raw: list[dict[str, Any]] | None) -> list[Tag]:
    return [
        Tag(
            name=_as_str(item.get("name")),
            slug=_as_str(item.get("slug")),
            source_id=_as_int(item.get("id")),
        )
        for item in raw or []
    ]


def _normalize_attributes(raw: list[dict[str, Any]] | None) -> list[Attribute]:
    result: list[Attribute] = []
    for item in raw or []:
        # ویژگی سراسری معمولاً id != 0 و slug مثل pa_color دارد
        source_id = _as_int(item.get("id"))
        slug = _as_str(item.get("slug"))
        taxonomy = slug if (slug.startswith("pa_") or (source_id and source_id > 0)) else None
        result.append(
            Attribute(
                name=_as_str(item.get("name")),
                options=[_as_str(o) for o in item.get("options", []) or []],
                position=_as_int(item.get("position")) or 0,
                visible=bool(item.get("visible", True)),
                variation=bool(item.get("variation", False)),
                source_id=source_id if source_id else None,
                taxonomy=taxonomy,
            )
        )
    return result


def _normalize_images(raw: list[dict[str, Any]] | None) -> list[Image]:
    result: list[Image] = []
    for idx, item in enumerate(raw or []):
        src = _as_str(item.get("src"))
        if not src:
            continue
        result.append(
            Image(
                src=src,
                alt=_as_str(item.get("alt")),
                name=_as_str(item.get("name")),
                position=_as_int(item.get("position")) if item.get("position") is not None else idx,
                source_id=_as_int(item.get("id")),
            )
        )
    return result


def normalize_api_variation(raw: dict[str, Any]) -> Variation:
    """تبدیل یک تنوع خام ووکامرس به مدل ``Variation``."""
    # ویژگی‌های تنوع: لیست {name, option}
    attrs: dict[str, str] = {}
    for a in raw.get("attributes", []) or []:
        name = _as_str(a.get("name"))
        option = _as_str(a.get("option"))
        if name:
            attrs[name] = option

    image_raw = raw.get("image")
    image = None
    if isinstance(image_raw, dict) and image_raw.get("src"):
        image = Image(
            src=_as_str(image_raw.get("src")),
            alt=_as_str(image_raw.get("alt")),
            source_id=_as_int(image_raw.get("id")),
        )

    return Variation(
        source_id=_as_int(raw.get("id")),
        sku=_as_str(raw.get("sku")),
        regular_price=normalize_price(raw.get("regular_price")),
        sale_price=normalize_price(raw.get("sale_price")),
        description=_as_str(raw.get("description")),
        attributes=attrs,
        stock_status=coerce_enum(StockStatus, raw.get("stock_status"), StockStatus.IN_STOCK),
        stock_quantity=_as_int(raw.get("stock_quantity")),
        manage_stock=bool(raw.get("manage_stock", False)),
        image=image,
    )


def normalize_api_product(
    raw: dict[str, Any],
    variations: list[dict[str, Any]] | None = None,
) -> Product:
    """تبدیل یک محصول خام REST API ووکامرس به مدل ``Product``.

    ``variations`` لیست تنوع‌های خام است که از endpoint جداگانهٔ
    ``/products/<id>/variations`` واکشی می‌شود (فقط برای محصولات variable).
    """
    return Product(
        source_id=_as_int(raw.get("id")),
        sku=_as_str(raw.get("sku")),
        slug=_as_str(raw.get("slug")),
        name=_as_str(raw.get("name")),
        description=_as_str(raw.get("description")),
        short_description=_as_str(raw.get("short_description")),
        status=coerce_enum(ProductStatus, raw.get("status"), ProductStatus.PUBLISH),
        regular_price=normalize_price(raw.get("regular_price")),
        sale_price=normalize_price(raw.get("sale_price")),
        stock_status=coerce_enum(StockStatus, raw.get("stock_status"), StockStatus.IN_STOCK),
        stock_quantity=_as_int(raw.get("stock_quantity")),
        manage_stock=bool(raw.get("manage_stock", False)),
        type=coerce_enum(ProductType, raw.get("type"), ProductType.SIMPLE),
        categories=_normalize_categories(raw.get("categories")),
        tags=_normalize_tags(raw.get("tags")),
        attributes=_normalize_attributes(raw.get("attributes")),
        variations=[normalize_api_variation(v) for v in (variations or [])],
        images=_normalize_images(raw.get("images")),
        meta={
            str(m.get("key")): m.get("value")
            for m in raw.get("meta_data", []) or []
            if isinstance(m, dict) and m.get("key")
        },
        source_url=_as_str(raw.get("permalink")),
    )
