"""راهبرد واکشی HTML برای اسکرپر.

با جداکردن «واکشی» از «تجزیه»، می‌توان بعداً برای سایت‌های JS-heavy یک
``PlaywrightFetcher`` نوشت و بدون تغییر منطق اسکرپر آن را جایگزین کرد.
"""

from __future__ import annotations

import abc
import logging
import time

import httpx

from woochin.config import constants

from ..base import ConnectorError, ExtractionError, RateLimitError

_log = logging.getLogger("woochin.source.fetcher")


class Fetcher(abc.ABC):
    """رابط واکشی محتوای یک نشانی."""

    @abc.abstractmethod
    def get(self, url: str) -> str:
        """واکشی و بازگرداندن متن HTML یک صفحه."""

    def close(self) -> None:  # pragma: no cover - پیش‌فرض بدون عملیات
        pass

    def __enter__(self) -> "Fetcher":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()


class HttpxFetcher(Fetcher):
    """واکشی ساده با ``httpx`` + رعایت تأخیر ادب‌آمیز بین درخواست‌ها."""

    def __init__(
        self,
        *,
        delay: float = constants.DEFAULT_SCRAPE_DELAY,
        timeout: float = constants.DEFAULT_TIMEOUT,
        user_agent: str = constants.DEFAULT_USER_AGENT,
        verify_ssl: bool = True,
        max_retries: int = constants.DEFAULT_MAX_RETRIES,
        backoff_factor: float = constants.DEFAULT_BACKOFF_FACTOR,
    ) -> None:
        self._delay = max(0.0, delay)
        self._max_retries = max(0, max_retries)
        self._backoff = backoff_factor
        self._last_ts = 0.0
        self._client = httpx.Client(
            timeout=timeout,
            verify=verify_ssl,
            follow_redirects=True,
            headers={
                "User-Agent": user_agent,
                "Accept": "text/html,application/xhtml+xml",
                "Accept-Language": "fa,en;q=0.8",
            },
        )

    def _respect_delay(self) -> None:
        if self._delay <= 0:
            return
        elapsed = time.monotonic() - self._last_ts
        if elapsed < self._delay:
            time.sleep(self._delay - elapsed)

    def get(self, url: str) -> str:
        for attempt in range(self._max_retries + 1):
            self._respect_delay()
            try:
                response = self._client.get(url)
                self._last_ts = time.monotonic()
            except (httpx.ConnectError, httpx.TimeoutException) as exc:
                if attempt < self._max_retries:
                    time.sleep(self._backoff * (2**attempt))
                    continue
                raise ConnectorError(
                    "اتصال به صفحهٔ منبع برقرار نشد.", detail=f"{url} — {exc}"
                ) from exc
            except httpx.HTTPError as exc:
                raise ConnectorError("خطای شبکه هنگام واکشی صفحه.", detail=str(exc)) from exc

            if response.status_code == 429:
                if attempt < self._max_retries:
                    time.sleep(self._backoff * (2 ** (attempt + 1)))
                    continue
                raise RateLimitError("سرور منبع درخواست‌ها را محدود کرد (۴۲۹). تأخیر را افزایش دهید.")
            if response.status_code in (500, 502, 503, 504) and attempt < self._max_retries:
                time.sleep(self._backoff * (2**attempt))
                continue
            if response.is_success:
                return response.text
            raise ExtractionError(
                f"صفحه با کد {response.status_code} پاسخ داد.", detail=url
            )
        raise ExtractionError("واکشی صفحه پس از چند تلاش ناموفق بود.", detail=url)

    def close(self) -> None:
        self._client.close()
