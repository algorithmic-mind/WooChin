"""مدل دادهٔ یکپارچهٔ ``Product`` و ``Variation``.

این مدل هدف نهایی نرمال‌سازی است: هر منبعی به این ساختار تبدیل می‌شود و مقصد
فقط با همین کار می‌کند. قیمت‌ها به‌صورت رشته نگه‌داری می‌شوند تا با فرمت بومی
ووکامرس (رشته‌های عددی یا تهی) سازگار بمانند؛ محاسبات عددی در موتور نگاشت (فاز ۳)
انجام می‌شود.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .attribute import Attribute
from .enums import ProductStatus, ProductType, StockStatus, coerce_enum
from .image import Image
from .taxonomy import Category, Tag


class Variation(BaseModel):
    """یک تنوع از محصول variable."""

    model_config = ConfigDict(str_strip_whitespace=True)

    source_id: int | None = None
    sku: str = ""
    regular_price: str = ""
    sale_price: str = ""
    description: str = ""

    # نگاشت نام ویژگی → مقدار انتخاب‌شده (مثل {"رنگ": "قرمز", "سایز": "L"})
    attributes: dict[str, str] = Field(default_factory=dict)

    stock_status: StockStatus = StockStatus.IN_STOCK
    stock_quantity: int | None = None
    manage_stock: bool = False

    image: Image | None = None

    @field_validator("stock_status", mode="before")
    @classmethod
    def _coerce_stock(cls, v: object) -> StockStatus:
        return coerce_enum(StockStatus, v, StockStatus.IN_STOCK)


class Product(BaseModel):
    """مدل یکپارچهٔ محصول."""

    model_config = ConfigDict(str_strip_whitespace=True)

    # ── شناسه‌ها ─────────────────────────────────────────────
    source_id: int | None = None
    sku: str = ""
    slug: str = ""

    # ── محتوا ────────────────────────────────────────────────
    name: str
    description: str = ""
    short_description: str = ""
    status: ProductStatus = ProductStatus.PUBLISH

    # ── قیمت ─────────────────────────────────────────────────
    regular_price: str = ""
    sale_price: str = ""
    currency: str = ""

    # ── موجودی ───────────────────────────────────────────────
    stock_status: StockStatus = StockStatus.IN_STOCK
    stock_quantity: int | None = None
    manage_stock: bool = False

    # ── نوع ──────────────────────────────────────────────────
    type: ProductType = ProductType.SIMPLE

    # ── طبقه‌بندی ─────────────────────────────────────────────
    categories: list[Category] = Field(default_factory=list)
    tags: list[Tag] = Field(default_factory=list)

    # ── ویژگی‌ها و تنوع‌ها ────────────────────────────────────
    attributes: list[Attribute] = Field(default_factory=list)
    variations: list[Variation] = Field(default_factory=list)

    # ── تصاویر (شاخص + گالری) ────────────────────────────────
    images: list[Image] = Field(default_factory=list)

    # ── متادیتا (ACF و افزونه‌ها) ─────────────────────────────
    meta: dict[str, Any] = Field(default_factory=dict)

    # ── منشأ ─────────────────────────────────────────────────
    source_url: str = ""

    # ── اعتبارسنجی نرم برای Enumها (داده‌های کثیف منبع) ──────
    @field_validator("status", mode="before")
    @classmethod
    def _coerce_status(cls, v: object) -> ProductStatus:
        return coerce_enum(ProductStatus, v, ProductStatus.PUBLISH)

    @field_validator("type", mode="before")
    @classmethod
    def _coerce_type(cls, v: object) -> ProductType:
        return coerce_enum(ProductType, v, ProductType.SIMPLE)

    @field_validator("stock_status", mode="before")
    @classmethod
    def _coerce_stock(cls, v: object) -> StockStatus:
        return coerce_enum(StockStatus, v, StockStatus.IN_STOCK)

    # ── کمک‌پراپرتی‌ها ────────────────────────────────────────
    @property
    def is_variable(self) -> bool:
        return self.type == ProductType.VARIABLE

    @property
    def featured_image(self) -> Image | None:
        """تصویر شاخص (اولین تصویر بر اساس position)."""
        if not self.images:
            return None
        return sorted(self.images, key=lambda i: i.position)[0]

    @property
    def gallery_images(self) -> list[Image]:
        """تصاویر گالری (همه به‌جز شاخص)."""
        ordered = sorted(self.images, key=lambda i: i.position)
        return ordered[1:]

    @property
    def effective_price(self) -> str:
        """قیمت مؤثر: قیمت حراج در صورت وجود، وگرنه قیمت عادی."""
        return self.sale_price or self.regular_price

    def identity_key(self) -> str:
        """کلید هویتی برای تشخیص تکراری (SKU، وگرنه اسلاگ، وگرنه source_id)."""
        return self.sku or self.slug or (str(self.source_id) if self.source_id else self.name)
