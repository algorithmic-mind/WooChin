"""کانکتورهای منبع و مقصد.

* ``source`` — استخراج محصول از سایت مبدأ (API یا Scraper).
* ``target`` — درج محصول در سایت مقصد (فاز ۴).
"""

from __future__ import annotations

from .base import (
    AuthenticationError,
    ConnectionResult,
    ConnectorError,
    ExtractionError,
    RateLimitError,
    SourceConnector,
)

__all__ = [
    "AuthenticationError",
    "ConnectionResult",
    "ConnectorError",
    "ExtractionError",
    "RateLimitError",
    "SourceConnector",
]
