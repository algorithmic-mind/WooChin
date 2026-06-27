"""مدل‌های دادهٔ یکپارچه (pydantic v2).

هر منبع داده‌ای (REST API یا Scraper) به این مدل‌ها نرمال می‌شود تا لایهٔ مقصد
فقط با یک نمایش واحد کار کند.
"""

from __future__ import annotations

from .attribute import Attribute
from .enums import ProductStatus, ProductType, StockStatus, coerce_enum
from .image import Image
from .product import Product, Variation
from .taxonomy import Category, Tag

__all__ = [
    "Attribute",
    "Category",
    "Image",
    "Product",
    "ProductStatus",
    "ProductType",
    "StockStatus",
    "Tag",
    "Variation",
    "coerce_enum",
]
