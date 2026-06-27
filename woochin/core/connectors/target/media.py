"""آپلود تصویر به کتابخانهٔ رسانهٔ وردپرس مقصد (WP REST API).

تصویر از سایت مبدأ دانلود و سپس با Application Password به
``/wp-json/wp/v2/media`` آپلود می‌شود؛ ``media_id`` بازگشتی به محصول وصل می‌گردد.
"""

from __future__ import annotations

import hashlib
import logging
import mimetypes
import re
from pathlib import PurePosixPath
from urllib.parse import unquote, urlparse

import httpx

from woochin.config import constants

from ..base import ConnectorError

_log = logging.getLogger("woochin.target.media")


def _ascii_safe_filename(name: str, content_type: str, src: str) -> str:
    """نام فایل ASCII-امن برای هدر Content-Disposition.

    هدرهای HTTP باید ASCII باشند؛ نام فایل فارسی باعث خطای «ascii codec can't
    encode» می‌شد. اینجا کاراکترهای غیرمجاز حذف و در صورت خالی‌شدن، از هشِ آدرس
    استفاده می‌شود. پسوند معتبر حفظ یا از نوع محتوا استنتاج می‌شود.
    """
    name = unquote(name or "")
    stem, _, ext = name.rpartition(".")
    if not stem:
        stem = name
    ext = ext.lower()
    if not re.fullmatch(r"[A-Za-z0-9]{1,5}", ext):
        ext = (mimetypes.guess_extension(content_type) or ".jpg").lstrip(".")
    safe_stem = re.sub(r"[^A-Za-z0-9_-]+", "", stem).strip("-_")
    if not safe_stem:
        safe_stem = "img-" + hashlib.md5(src.encode("utf-8")).hexdigest()[:10]
    return f"{safe_stem}.{ext}"


class MediaUploader:
    """آپلودکنندهٔ تصویر با کش بر اساس آدرس مبدأ (جلوگیری از آپلود تکراری)."""

    def __init__(
        self,
        base_url: str,
        wp_username: str,
        wp_app_password: str,
        *,
        timeout: float = constants.DEFAULT_TIMEOUT,
        verify_ssl: bool = True,
        user_agent: str = constants.DEFAULT_USER_AGENT,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._auth = (wp_username, wp_app_password)
        self._client = httpx.Client(
            base_url=self._base_url,
            timeout=timeout,
            verify=verify_ssl,
            follow_redirects=True,
            headers={"User-Agent": user_agent},
        )
        # کلاینت جدا برای دانلود از مبدأ (بدون auth مقصد)
        self._downloader = httpx.Client(
            timeout=timeout, follow_redirects=True, headers={"User-Agent": user_agent}
        )
        self._cache: dict[str, int] = {}

    def upload_from_url(self, src: str, alt: str = "") -> int:
        """دانلود تصویر از ``src`` و آپلود به مقصد؛ ``media_id`` را برمی‌گرداند."""
        if src in self._cache:
            return self._cache[src]

        data, content_type, filename = self._download(src)
        safe_name = _ascii_safe_filename(filename, content_type, src)
        try:
            response = self._client.post(
                f"{constants.WP_API_PATH}/media",
                content=data,
                headers={
                    "Content-Disposition": f'attachment; filename="{safe_name}"',
                    "Content-Type": content_type,
                },
                auth=self._auth,
            )
        except httpx.HTTPError as exc:
            raise ConnectorError("آپلود تصویر به مقصد ناموفق بود.", detail=str(exc)) from exc

        if response.status_code in (401, 403):
            raise ConnectorError(
                "آپلود رسانه رد شد. نام کاربری وردپرس و Application Password مقصد را بررسی کنید."
            )
        if not response.is_success:
            raise ConnectorError(
                f"آپلود تصویر با کد {response.status_code} ناموفق بود.",
                detail=(response.text or "")[:200],
            )

        media_id = int(response.json().get("id"))
        self._cache[src] = media_id
        _log.info("تصویر آپلود شد: %s → media_id=%s", filename, media_id)
        return media_id

    def _download(self, src: str) -> tuple[bytes, str, str]:
        try:
            response = self._downloader.get(src)
        except httpx.HTTPError as exc:
            raise ConnectorError("دانلود تصویر از مبدأ ناموفق بود.", detail=f"{src} — {exc}") from exc
        if not response.is_success:
            raise ConnectorError(f"دانلود تصویر با کد {response.status_code} ناموفق بود.", detail=src)

        content_type = response.headers.get("Content-Type", "image/jpeg").split(";")[0].strip()
        name = PurePosixPath(urlparse(src).path).name or "image"
        if "." not in name:
            ext = mimetypes.guess_extension(content_type) or ".jpg"
            name = f"{name}{ext}"
        return response.content, content_type, name

    def close(self) -> None:
        self._client.close()
        self._downloader.close()
