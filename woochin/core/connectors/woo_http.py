"""کلاینت HTTP سینک برای REST API ووکامرس.

این کلاس مسئول احراز هویت، تلاش مجدد با backoff نمایی، و **نگاشت خطاها به پیام
فارسی قابل‌فهم** است. هم ``ApiSource`` (استخراج) و هم ``WooApiTarget`` (import در
فاز ۴) از آن استفاده می‌کنند.

نکته دربارهٔ احراز هویت: روی HTTPS از Basic Auth (هدر ``Authorization``) استفاده
می‌شود. برخی سرورها این هدر را حذف می‌کنند؛ در آن صورت گزینهٔ
``query_string_auth=True`` کلید/سکرت را به‌صورت پارامتر کوئری می‌فرستد.
"""

from __future__ import annotations

import logging
import time
from typing import Any

import httpx

from woochin.config import constants

from .base import (
    AuthenticationError,
    ConnectorError,
    ExtractionError,
    RateLimitError,
)

_log = logging.getLogger("woochin.http")


class WooHttpClient:
    """پوشش نازک روی ``httpx.Client`` مخصوص REST API ووکامرس."""

    def __init__(
        self,
        base_url: str,
        consumer_key: str,
        consumer_secret: str,
        *,
        timeout: float = constants.DEFAULT_TIMEOUT,
        verify_ssl: bool = True,
        user_agent: str = constants.DEFAULT_USER_AGENT,
        max_retries: int = constants.DEFAULT_MAX_RETRIES,
        backoff_factor: float = constants.DEFAULT_BACKOFF_FACTOR,
        query_string_auth: bool = False,
        api_path: str = constants.WC_API_PATH,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_path = api_path
        self._key = consumer_key
        self._secret = consumer_secret
        self._query_string_auth = query_string_auth
        self._max_retries = max(0, max_retries)
        self._backoff = backoff_factor

        self._client = httpx.Client(
            base_url=self.base_url,
            timeout=timeout,
            verify=verify_ssl,
            follow_redirects=True,
            headers={"User-Agent": user_agent, "Accept": "application/json"},
        )

    # ── درخواست با retry و نگاشت خطا ────────────────────────────
    def request(
        self,
        method: str,
        endpoint: str,
        *,
        params: dict[str, Any] | None = None,
        json: Any | None = None,
    ) -> httpx.Response:
        """ارسال یک درخواست به API ووکامرس و بازگرداندن پاسخ موفق.

        خطاهای موقت (۴۲۹ و ۵xx و قطعی شبکه) با backoff نمایی تکرار می‌شوند.
        خطاهای دائمی به استثنای ``ConnectorError`` با پیام فارسی نگاشت می‌شوند.
        """
        url = f"{self.api_path}/{endpoint.lstrip('/')}"
        params = dict(params or {})
        auth: tuple[str, str] | None = None
        if self._query_string_auth:
            params["consumer_key"] = self._key
            params["consumer_secret"] = self._secret
        else:
            auth = (self._key, self._secret)

        last_exc: Exception | None = None
        for attempt in range(self._max_retries + 1):
            try:
                response = self._client.request(method, url, params=params, json=json, auth=auth)
            except (httpx.ConnectError, httpx.TimeoutException) as exc:
                last_exc = exc
                if attempt < self._max_retries:
                    self._sleep_backoff(attempt)
                    continue
                raise ConnectorError(
                    "اتصال به سرور برقرار نشد. نشانی سایت و دسترسی اینترنت را بررسی کنید.",
                    detail=str(exc),
                ) from exc
            except httpx.HTTPError as exc:  # سایر خطاهای انتقال
                raise ConnectorError("خطای ارتباط شبکه رخ داد.", detail=str(exc)) from exc

            # ── کدهای وضعیت ──
            if response.status_code == 429:
                last_exc = RateLimitError("سرور درخواست‌های زیادی دریافت کرده است.")
                if attempt < self._max_retries:
                    self._sleep_backoff(attempt, response)
                    continue
                raise RateLimitError(
                    "سرور به‌دلیل تعداد زیاد درخواست پاسخ نداد (۴۲۹). کمی بعد دوباره تلاش کنید."
                )
            if response.status_code in (500, 502, 503, 504):
                last_exc = ExtractionError(f"خطای سرور ({response.status_code}).")
                if attempt < self._max_retries:
                    self._sleep_backoff(attempt)
                    continue

            if response.is_success:
                return response

            self._raise_for_status(response)

        # نظری نباید به اینجا برسد
        raise ExtractionError("درخواست پس از چند تلاش ناموفق بود.", detail=str(last_exc))

    def _sleep_backoff(self, attempt: int, response: httpx.Response | None = None) -> None:
        delay = self._backoff * (2**attempt)
        if response is not None:
            retry_after = response.headers.get("Retry-After")
            if retry_after and retry_after.isdigit():
                delay = max(delay, float(retry_after))
        _log.debug("تلاش مجدد پس از %.1f ثانیه (تلاش %d)", delay, attempt + 1)
        time.sleep(delay)

    def _raise_for_status(self, response: httpx.Response) -> None:
        """نگاشت پاسخ ناموفق به استثنای فارسی."""
        detail = ""
        try:
            body = response.json()
            if isinstance(body, dict):
                detail = str(body.get("message") or body.get("code") or "")
        except (ValueError, httpx.HTTPError):
            detail = (response.text or "")[:200]

        code = response.status_code
        if code in (401, 403):
            raise AuthenticationError(
                "احراز هویت ناموفق بود. کلید مصرف‌کننده (consumer key) و سکرت یا دسترسی آن را بررسی کنید.",
                detail=detail,
            )
        if code == 404:
            raise ExtractionError(
                "نقطهٔ انتهایی یافت نشد (۴۰۴). از فعال‌بودن REST API ووکامرس و درستی نشانی سایت مطمئن شوید.",
                detail=detail,
            )
        raise ExtractionError(f"پاسخ غیرمنتظره از سرور ({code}).", detail=detail)

    # ── کمکی‌ها ─────────────────────────────────────────────────
    def get_json(self, endpoint: str, *, params: dict[str, Any] | None = None) -> Any:
        return self.request("GET", endpoint, params=params).json()

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "WooHttpClient":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()
