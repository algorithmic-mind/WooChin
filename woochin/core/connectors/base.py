"""رابط مشترک کانکتورهای منبع و سلسله‌مراتب خطاها.

همهٔ خطاهای کانکتور از ``ConnectorError`` ارث می‌برند و یک پیام **فارسی**
قابل‌نمایش به کاربر (``user_message``) دارند تا طبق الزامات غیرکارکردی، هیچ
استثنای خام به UI نرسد.
"""

from __future__ import annotations

import abc
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from woochin.core.models import Product
    from woochin.core.pipeline.filters import ExtractionFilters


# ── سلسله‌مراتب خطا ──────────────────────────────────────────────
class ConnectorError(Exception):
    """خطای پایهٔ کانکتور با پیام کاربرپسند فارسی."""

    def __init__(self, user_message: str, *, detail: str = "") -> None:
        super().__init__(user_message if not detail else f"{user_message} — {detail}")
        self.user_message = user_message
        self.detail = detail


class AuthenticationError(ConnectorError):
    """کلید/سکرت نامعتبر یا دسترسی غیرمجاز."""


class RateLimitError(ConnectorError):
    """سرور به‌خاطر تعداد زیاد درخواست پاسخ ۴۲۹ داده است."""


class ExtractionError(ConnectorError):
    """خطای عمومی هنگام واکشی یا تجزیهٔ داده."""


# ── نتیجهٔ تست اتصال ────────────────────────────────────────────
@dataclass
class ConnectionResult:
    """نتیجهٔ «تست اتصال» برای نمایش در UI."""

    ok: bool
    message: str
    details: dict[str, object] = field(default_factory=dict)


# نوع callback پیشرفت: (تعداد انجام‌شده، کل یا None، پیام)
ProgressCallback = Callable[[int, int | None, str], None]


# ── رابط منبع ────────────────────────────────────────────────────
class SourceConnector(abc.ABC):
    """قرارداد مشترک همهٔ منابع استخراج.

    پیاده‌سازی‌ها باید محصولات را به‌صورت مدل نرمال‌شدهٔ ``Product`` بازگردانند
    تا بقیهٔ خط لوله از جزئیات منبع بی‌اطلاع بماند.
    """

    name: str = "source"

    @abc.abstractmethod
    def test_connection(self) -> ConnectionResult:
        """بررسی در دسترس بودن منبع و صحت اعتبارنامه‌ها."""

    @abc.abstractmethod
    def count_products(self, filters: "ExtractionFilters") -> int | None:
        """تعداد کل محصولات منطبق با فیلتر (``None`` اگر قابل‌تعیین نباشد)."""

    @abc.abstractmethod
    def iter_products(
        self,
        filters: "ExtractionFilters",
        progress: ProgressCallback | None = None,
    ) -> Iterator["Product"]:
        """تولید محصولات نرمال‌شده یکی‌یکی (lazy) تا مصرف حافظه کنترل شود."""

    def close(self) -> None:
        """آزادسازی منابع (اتصال HTTP و ...). پیش‌فرض: بدون عملیات."""

    def __enter__(self) -> "SourceConnector":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()
