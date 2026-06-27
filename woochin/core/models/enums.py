"""شمارشی‌های (Enum) دامنهٔ ووکامرس و یک کمک‌تابع برای تبدیل امن."""

from __future__ import annotations

from enum import Enum
from typing import TypeVar


class ProductType(str, Enum):
    """نوع محصول ووکامرس."""

    SIMPLE = "simple"
    VARIABLE = "variable"
    GROUPED = "grouped"
    EXTERNAL = "external"


class ProductStatus(str, Enum):
    """وضعیت انتشار محصول."""

    PUBLISH = "publish"
    DRAFT = "draft"
    PENDING = "pending"
    PRIVATE = "private"


class StockStatus(str, Enum):
    """وضعیت موجودی انبار."""

    IN_STOCK = "instock"
    OUT_OF_STOCK = "outofstock"
    ON_BACKORDER = "onbackorder"


_E = TypeVar("_E", bound=Enum)


def coerce_enum(enum_cls: type[_E], value: object, default: _E) -> _E:
    """تبدیل امن یک مقدار خام به عضو Enum.

    اگر مقدار ناشناخته یا ``None`` باشد، ``default`` برگردانده می‌شود تا داده‌های
    کثیف منبع باعث خطای اعتبارسنجی نشوند.
    """
    if value is None or value == "":
        return default
    if isinstance(value, enum_cls):
        return value
    try:
        return enum_cls(str(value).strip().lower())
    except ValueError:
        return default
