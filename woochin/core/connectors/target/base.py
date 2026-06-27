"""رابط مقصد import. پیاده‌سازی ``WooApiTarget`` در فاز ۴ اضافه می‌شود.

این interface از حالا تعریف می‌شود تا قرارداد بین خط لولهٔ import و مقصد روشن
باشد و مدل داده‌ها سازگار بماند.
"""

from __future__ import annotations

import abc
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from ..base import ConnectionResult

if TYPE_CHECKING:
    from woochin.core.models import Product


@dataclass
class ImportOutcome:
    """نتیجهٔ import یک محصول به مقصد."""

    success: bool
    source_key: str
    target_id: int | None = None
    action: str = ""  # created | updated | skipped | failed
    message: str = ""
    details: dict[str, object] = field(default_factory=dict)


class TargetConnector(abc.ABC):
    """قرارداد مشترک مقصدهای import."""

    name: str = "target"

    @abc.abstractmethod
    def test_connection(self) -> ConnectionResult:
        """بررسی دسترسی و اعتبارنامه‌های مقصد."""

    @abc.abstractmethod
    def import_product(self, product: "Product") -> ImportOutcome:
        """درج یا به‌روزرسانی یک محصول در مقصد."""

    def fetch_categories(self) -> list[tuple[int, str]]:
        """فهرست دسته‌های مقصد به‌صورت (شناسه، نام). پیش‌فرض: خالی."""
        return []

    def close(self) -> None:
        pass
