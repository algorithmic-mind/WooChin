"""کارخانهٔ ساخت کانکتور منبع از روی اعتبارنامه‌ها.

این کارخانه باید **داخل worker thread** فراخوانی شود تا کلاینت httpx در همان
تردی ساخته شود که از آن استفاده می‌کند.
"""

from __future__ import annotations

from woochin.config.settings import Settings
from woochin.core.ai import AIEngine
from woochin.core.connectors.base import SourceConnector
from woochin.core.connectors.source import ApiSource, ScraperSource
from woochin.core.connectors.source.fetcher import HttpxFetcher
from woochin.core.connectors.target import ImportOptions, WooApiTarget
from woochin.core.security import Credentials, CredentialVault


def make_source(
    creds: Credentials,
    settings: Settings,
    *,
    scraper_with_details: bool = True,
    scraper_max_pages: int = 10,
) -> SourceConnector:
    """ساخت کانکتور منبع مناسب بر اساس نوع احراز هویت اعتبارنامه."""
    if creds.auth_type == "scraper":
        fetcher = HttpxFetcher(
            delay=settings.scrape_delay,
            timeout=settings.http_timeout,
            user_agent=settings.user_agent,
            verify_ssl=creds.verify_ssl and settings.verify_ssl,
            max_retries=settings.max_retries,
        )
        return ScraperSource(
            creds.base_url,
            fetcher=fetcher,
            with_details=scraper_with_details,
            max_pages=scraper_max_pages,
        )

    # پیش‌فرض: REST API ووکامرس
    return ApiSource.from_credentials(
        creds.base_url,
        creds.consumer_key,
        creds.consumer_secret,
        per_page=settings.per_page,
        timeout=settings.http_timeout,
        verify_ssl=creds.verify_ssl and settings.verify_ssl,
        query_string_auth=creds.query_string_auth,
        max_retries=settings.max_retries,
    )


def make_target(creds: Credentials, settings: Settings, options: ImportOptions) -> WooApiTarget:
    """ساخت کانکتور مقصد ووکامرس از روی اعتبارنامه (باید داخل worker thread فراخوانی شود)."""
    return WooApiTarget.from_credentials(creds, settings, options)


def make_ai_engine(settings: Settings, vault: CredentialVault) -> AIEngine:
    """ساخت موتور هوش مصنوعی از تنظیمات + کلید API رمزشده."""
    return AIEngine(
        vault.get_secret("openai_api_key"),
        model=settings.ai_model,
        base_url=settings.ai_base_url,
        system_prompt=settings.ai_system_prompt,
    )
