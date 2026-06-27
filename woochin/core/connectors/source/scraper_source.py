"""منبع استخراج مبتنی بر اسکرپینگ (وقتی REST API در دسترس نیست).

از صفحات shop/category با تشخیص نشانه‌گذاری استاندارد ووکامرس استخراج می‌کند.
برای قالب‌های رایج (Storefront، Astra، Flatsome و …) که از مارک‌آپ هستهٔ ووکامرس
استفاده می‌کنند کار می‌کند. اگر سایت محصولات را با AJAX/infinite-scroll بارگذاری
کند، باید بعداً ``PlaywrightFetcher`` تزریق شود (معماری برای این آماده است).
"""

from __future__ import annotations

import json
import logging
import re
from collections.abc import Iterator
from typing import Any
from urllib.parse import urlparse

from bs4 import BeautifulSoup
from bs4.element import Tag as BsTag

from woochin.config import constants
from woochin.core.pricing import normalize_display_price
from woochin.core.models import (
    Attribute,
    Category,
    Image,
    Product,
    ProductType,
    Variation,
)

from ..base import ConnectionResult, ConnectorError, ProgressCallback, SourceConnector
from .fetcher import Fetcher, HttpxFetcher

_log = logging.getLogger("woochin.source.scraper")

# تبدیل ارقام فارسی/عربی به لاتین
_DIGIT_MAP = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")

# انتخاب پارسر BeautifulSoup یک‌بار (lxml اگر موجود بود، وگرنه html.parser)
try:  # pragma: no cover - بسته به محیط
    BeautifulSoup("<x></x>", "lxml")
    _PARSER = "lxml"
except Exception:  # noqa: BLE001
    _PARSER = "html.parser"
    _log.warning("کتابخانهٔ lxml در دسترس نیست؛ از html.parser استفاده می‌شود.")


def _soup(html: str) -> BeautifulSoup:
    return BeautifulSoup(html, _PARSER)


def _clean_number(text: str | None) -> str:
    """نرمال‌سازی هوشمند قیمتِ نمایشی (جداکنندهٔ هزار، ارقام فارسی، اعشار)."""
    return normalize_display_price(text)


def _slug_from_url(url: str) -> str:
    path = urlparse(url).path.rstrip("/")
    return path.rsplit("/", 1)[-1] if path else ""


def _parse_price_block(price_el: BsTag | None) -> tuple[str, str]:
    """استخراج (قیمت عادی، قیمت حراج) از بلوک قیمت ووکامرس."""
    if price_el is None:
        return "", ""
    ins = price_el.find("ins")
    del_ = price_el.find("del")
    if ins and del_:
        return _clean_number(del_.get_text()), _clean_number(ins.get_text())
    amount = price_el.find(class_="woocommerce-Price-amount")
    if amount:
        return _clean_number(amount.get_text()), ""
    return _clean_number(price_el.get_text()), ""


def _is_placeholder(src: str) -> bool:
    return not src or "placeholder" in src.lower()


# انتخابگرهای توضیحات برای قالب‌های مختلف (استاندارد، صفحه‌ساز، المنتور)
_SHORT_DESC_SELECTORS = [
    ".woocommerce-product-details__short-description",
    ".summary .woocommerce-product-details__short-description",
    ".product-short-description",
    ".summary [itemprop='description']",
]
_FULL_DESC_SELECTORS = [
    "#tab-description",
    ".woocommerce-Tabs-panel--description",
    ".wc-tab-description",
    "[id*='tab-description']",
    ".woocommerce-tabs .panel.entry-content",
    ".elementor-widget-woocommerce-product-content .elementor-widget-container",
    "#product-description",
    ".product-description",
]


def _first_inner_html(soup: BeautifulSoup, selectors: list[str]) -> str:
    """اولین انتخابگری که محتوای متنیِ واقعی دارد را به‌صورت HTML برمی‌گرداند."""
    for selector in selectors:
        element = soup.select_one(selector)
        if element is not None and element.get_text(strip=True):
            return element.decode_contents().strip()
    return ""


class ScraperSource(SourceConnector):
    """استخراج محصولات با اسکرپینگ صفحات ووکامرس."""

    name = "scraper"

    def __init__(
        self,
        start_url: str,
        *,
        fetcher: Fetcher | None = None,
        with_details: bool = True,
        max_pages: int = constants.DEFAULT_SCRAPE_MAX_PAGES,
    ) -> None:
        if not start_url:
            raise ConnectorError("نشانی صفحهٔ فروشگاه یا دسته برای اسکرپینگ لازم است.")
        self._start_url = start_url
        self._fetcher = fetcher or HttpxFetcher()
        self._with_details = with_details
        self._max_pages = max(1, max_pages)

    # ── تست اتصال ───────────────────────────────────────────────
    def test_connection(self) -> ConnectionResult:
        try:
            html = self._fetcher.get(self._start_url)
        except ConnectorError as exc:
            return ConnectionResult(ok=False, message=exc.user_message, details={"detail": exc.detail})
        items = self._extract_listing(_soup(html))
        if items:
            return ConnectionResult(
                ok=True,
                message=f"صفحه در دسترس است و {len(items)} محصول در صفحهٔ اول شناسایی شد.",
                details={"first_page_count": len(items)},
            )
        return ConnectionResult(
            ok=False,
            message=(
                "صفحه باز شد اما ساختار محصولات ووکامرس پیدا نشد. "
                "احتمالاً محصولات با جاوااسکریپت بارگذاری می‌شوند (به لایهٔ Playwright نیاز است)."
            ),
        )

    def count_products(self, filters: Any) -> int | None:
        # اسکرپر بدون پیمایش کامل نمی‌تواند تعداد کل را بداند.
        return None

    # ── پیمایش ──────────────────────────────────────────────────
    def iter_products(
        self,
        filters: Any,
        progress: ProgressCallback | None = None,
    ) -> Iterator[Product]:
        limit = getattr(filters, "limit", None)
        emitted = 0
        page_url: str | None = self._start_url
        pages = 0

        while page_url and pages < self._max_pages:
            html = self._fetcher.get(page_url)
            soup = _soup(html)
            listing = self._extract_listing(soup)

            for url, card in listing:
                product = self._build_product(url, card)
                if product is None:
                    continue
                if filters is not None and hasattr(filters, "matches") and not filters.matches(product):
                    continue
                emitted += 1
                if progress is not None:
                    progress(emitted, None, f"اسکرپ: {product.name or url}")
                yield product
                if limit and emitted >= limit:
                    return

            pages += 1
            page_url = self._next_page(soup)

    def _build_product(self, url: str, card: dict[str, Any]) -> Product | None:
        """ساخت ``Product`` از کارت لیستینگ و (در صورت فعال‌بودن) صفحهٔ تک‌محصول."""
        if not self._with_details:
            return self._parse_listing_card(url, card)
        try:
            html = self._fetcher.get(url)
        except ConnectorError as exc:
            _log.warning("واکشی صفحهٔ محصول ناموفق بود: %s — %s", url, exc.user_message)
            return self._parse_listing_card(url, card)
        return self._parse_product_page(html, url)

    # ── تجزیهٔ صفحهٔ لیستینگ ─────────────────────────────────────
    def _extract_listing(self, soup: BeautifulSoup) -> list[tuple[str, dict[str, Any]]]:
        items: list[tuple[str, dict[str, Any]]] = []
        seen: set[str] = set()
        for li in soup.select("ul.products li.product, .products .product"):
            link = li.select_one("a.woocommerce-LoopProduct-link") or li.find("a", href=True)
            if not (link and link.get("href")):
                continue
            url = link["href"]
            if url in seen:
                continue
            seen.add(url)
            name_el = li.select_one(".woocommerce-loop-product__title") or li.find(["h2", "h3"])
            img_el = li.find("img")
            card = {
                "name": name_el.get_text(strip=True) if name_el else "",
                "image": (img_el.get("data-src") or img_el.get("src") or "") if img_el else "",
                "price_html": str(li.select_one(".price") or ""),
            }
            items.append((url, card))
        return items

    def _next_page(self, soup: BeautifulSoup) -> str | None:
        link = soup.select_one("a.next.page-numbers") or soup.select_one(".woocommerce-pagination a.next")
        if link and link.get("href"):
            return link["href"]
        return None

    def _parse_listing_card(self, url: str, card: dict[str, Any]) -> Product:
        price_el = _soup(card.get("price_html", "")).find(class_="price") if card.get("price_html") else None
        regular, sale = _parse_price_block(price_el)
        images = []
        if not _is_placeholder(card.get("image", "")):
            images.append(Image(src=card["image"], alt=card.get("name", ""), position=0))
        return Product(
            name=card.get("name") or _slug_from_url(url),
            slug=_slug_from_url(url),
            regular_price=regular,
            sale_price=sale,
            images=images,
            source_url=url,
            type=ProductType.SIMPLE,
        )

    # ── تجزیهٔ صفحهٔ تک‌محصول ────────────────────────────────────
    def _parse_product_page(self, html: str, url: str) -> Product:
        soup = _soup(html)
        summary = soup.select_one(".summary") or soup

        title_el = soup.select_one("h1.product_title") or soup.select_one(".product_title")
        name = title_el.get_text(strip=True) if title_el else _slug_from_url(url)

        regular, sale = _parse_price_block(summary.select_one(".price"))

        sku_el = soup.select_one(".sku")
        sku = sku_el.get_text(strip=True) if sku_el else ""
        if sku.lower() in ("n/a", "na", "—", "-"):
            sku = ""

        short_desc = _first_inner_html(soup, _SHORT_DESC_SELECTORS)
        description = _first_inner_html(soup, _FULL_DESC_SELECTORS)

        categories = [
            Category(name=a.get_text(strip=True), slug=_slug_from_url(a.get("href", "")))
            for a in soup.select(".product_meta .posted_in a, .posted_in a")
            if a.get_text(strip=True)
        ]

        images = self._parse_gallery(soup)

        form = soup.select_one("form.variations_form")
        product_type = ProductType.VARIABLE if form is not None else ProductType.SIMPLE
        attributes, variations = (
            self._parse_variations(form) if form is not None else ([], [])
        )

        return Product(
            sku=sku,
            slug=_slug_from_url(url),
            name=name,
            description=description,
            short_description=short_desc,
            regular_price=regular,
            sale_price=sale,
            type=product_type,
            categories=categories,
            attributes=attributes,
            variations=variations,
            images=images,
            source_url=url,
        )

    def _parse_gallery(self, soup: BeautifulSoup) -> list[Image]:
        images: list[Image] = []
        seen: set[str] = set()
        for idx, fig in enumerate(soup.select(".woocommerce-product-gallery__image")):
            link = fig.find("a", href=True)
            img = fig.find("img")
            src = ""
            if link and link.get("href"):
                src = link["href"]
            elif img:
                src = img.get("data-large_image") or img.get("data-src") or img.get("src") or ""
            if _is_placeholder(src) or src in seen:
                continue
            seen.add(src)
            images.append(Image(src=src, alt=(img.get("alt", "") if img else ""), position=idx))
        if not images:  # fallback به تصویر شاخص
            main = soup.select_one("img.wp-post-image")
            if main and not _is_placeholder(main.get("src", "")):
                images.append(Image(src=main["src"], alt=main.get("alt", ""), position=0))
        return images

    def _parse_variations(self, form: BsTag) -> tuple[list[Attribute], list[Variation]]:
        """استخراج ویژگی‌ها و تنوع‌ها از فرم variable ووکامرس."""
        attributes: list[Attribute] = []
        for sel in form.select("select[name^='attribute_']"):
            name = sel.get("data-attribute_name") or sel.get("name", "").replace("attribute_", "")
            options = [
                o.get_text(strip=True)
                for o in sel.find_all("option")
                if o.get("value")
            ]
            attributes.append(Attribute(name=name, options=options, variation=True))

        variations: list[Variation] = []
        raw_json = form.get("data-product_variations")
        if raw_json and raw_json not in ("false", "[]"):
            try:
                data = json.loads(raw_json)
            except (ValueError, TypeError):
                data = []
            for v in data or []:
                attrs = {
                    k.replace("attribute_", ""): str(val)
                    for k, val in (v.get("attributes") or {}).items()
                }
                image = None
                img_data = v.get("image") or {}
                if isinstance(img_data, dict) and img_data.get("full_src"):
                    image = Image(src=str(img_data["full_src"]), alt=str(img_data.get("alt", "")))
                variations.append(
                    Variation(
                        source_id=v.get("variation_id"),
                        sku=str(v.get("sku") or ""),
                        regular_price=_clean_number(str(v.get("display_regular_price", ""))),
                        sale_price=(
                            _clean_number(str(v.get("display_price", "")))
                            if v.get("display_price") != v.get("display_regular_price")
                            else ""
                        ),
                        attributes=attrs,
                        image=image,
                    )
                )
        else:
            _log.info("تنوع‌ها به‌صورت JSON در صفحه نبودند؛ فقط ویژگی‌ها استخراج شد.")
        return attributes, variations

    def close(self) -> None:
        self._fetcher.close()
