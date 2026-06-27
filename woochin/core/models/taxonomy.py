"""مدل‌های دسته‌بندی و برچسب."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class Category(BaseModel):
    """دستهٔ محصول. ``parent`` به اسلاگ دستهٔ والد اشاره می‌کند (یا ``None``)."""

    model_config = ConfigDict(str_strip_whitespace=True)

    name: str
    slug: str = ""
    parent: str | None = None
    source_id: int | None = None
    target_id: int | None = None  # شناسهٔ دسته در مقصد (پس از نگاشت/ساخت در فاز ۴)

    def key(self) -> str:
        """کلید یکتا برای نگاشت و حذف تکراری (اسلاگ یا نام نرمال‌شده)."""
        return (self.slug or self.name).strip().lower()


class Tag(BaseModel):
    """برچسب محصول."""

    model_config = ConfigDict(str_strip_whitespace=True)

    name: str
    slug: str = ""
    source_id: int | None = None

    def key(self) -> str:
        return (self.slug or self.name).strip().lower()
