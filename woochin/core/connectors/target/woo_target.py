"""کانکتور مقصد: درج محصولات در ووکامرس از طریق REST API (فاز ۴).

قابلیت‌ها:
* ساخت/یافتن خودکار دسته‌های موردنیاز در مقصد
* آپلود تصویر (واقعی به Media Library) یا sideload با URL مبدأ
* پشتیبانی از محصولات variable (والد سپس تنوع‌ها)
* مدیریت تکراری بر اساس SKU: skip / update / create
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

from woochin.config import constants
from woochin.core.models import Product, ProductType
from woochin.core.pricing import normalize_price

from ..base import ConnectionResult, ConnectorError
from ..woo_http import WooHttpClient
from .base import ImportOutcome, TargetConnector
from .media import MediaUploader

_log = logging.getLogger("woochin.target.woo")


@dataclass
class ImportOptions:
    """گزینه‌های ایمپورت."""

    image_mode: str = "upload"        # upload | sideload | none
    duplicate_mode: str = "skip"      # skip | update | create
    default_status: str = ""          # بازنویسی وضعیت یا "" برای حفظ وضعیت محصول
    category_mode: str = "auto"       # auto = ساخت/یافتن از مبدأ | fixed = همه در یک دستهٔ مقصد
    default_category_id: int | None = None  # وقتی category_mode == "fixed"


class WooApiTarget(TargetConnector):
    """درج محصولات در سایت مقصد ووکامرس."""

    name = "woo_api"

    def __init__(
        self,
        woo_client: WooHttpClient,
        media: MediaUploader | None = None,
        options: ImportOptions | None = None,
    ) -> None:
        self._woo = woo_client
        self._media = media
        self._options = options or ImportOptions()
        self._category_cache: dict[str, int] = {}

    @classmethod
    def from_credentials(cls, creds, settings, options: ImportOptions) -> "WooApiTarget":
        woo = WooHttpClient(
            creds.base_url,
            creds.consumer_key,
            creds.consumer_secret,
            timeout=settings.http_timeout,
            verify_ssl=creds.verify_ssl and settings.verify_ssl,
            user_agent=settings.user_agent,
            max_retries=settings.max_retries,
            query_string_auth=creds.query_string_auth,
        )
        media = None
        if options.image_mode == "upload" and creds.wp_username and creds.wp_app_password:
            media = MediaUploader(
                creds.base_url,
                creds.wp_username,
                creds.wp_app_password,
                timeout=settings.http_timeout,
                verify_ssl=creds.verify_ssl and settings.verify_ssl,
                user_agent=settings.user_agent,
            )
        return cls(woo, media, options)

    # ── تست اتصال ───────────────────────────────────────────────
    def test_connection(self) -> ConnectionResult:
        try:
            self._woo.request("GET", "products", params={"per_page": 1})
        except ConnectorError as exc:
            return ConnectionResult(ok=False, message=exc.user_message, details={"detail": exc.detail})
        return ConnectionResult(ok=True, message="اتصال به مقصد موفق بود (دسترسی نوشتن لازم است).")

    # ── درج یک محصول ────────────────────────────────────────────
    def import_product(self, product: Product) -> ImportOutcome:
        key = product.identity_key()
        try:
            return self._do_import(product, key)
        except ConnectorError as exc:
            return ImportOutcome(
                success=False, source_key=key, action="failed", message=exc.user_message
            )

    def _do_import(self, product: Product, key: str) -> ImportOutcome:
        existing_id = self._find_by_sku(product.sku) if product.sku else None
        if existing_id and self._options.duplicate_mode == "skip":
            return ImportOutcome(
                success=True, source_key=key, target_id=existing_id, action="skipped",
                message="SKU تکراری بود؛ رد شد.",
            )

        category_ids = self._resolve_categories(product.categories)
        images = self._build_images(product)
        payload = self._build_payload(product, category_ids, images)

        if existing_id and self._options.duplicate_mode == "update":
            data = self._woo.request("PUT", f"products/{existing_id}", json=payload).json()
            target_id, action = existing_id, "updated"
        else:
            data = self._woo.request("POST", "products", json=payload).json()
            target_id, action = int(data.get("id")), "created"

        if product.type == ProductType.VARIABLE and product.variations:
            self._create_variations(target_id, product)

        return ImportOutcome(
            success=True, source_key=key, target_id=target_id, action=action,
            message="با موفقیت درج شد.",
        )

    # ── کمکی‌ها ─────────────────────────────────────────────────
    def _find_by_sku(self, sku: str) -> int | None:
        data = self._woo.get_json("products", params={"sku": sku})
        if isinstance(data, list) and data:
            return int(data[0].get("id"))
        return None

    def fetch_categories(self) -> list[tuple[int, str]]:
        """دریافت فهرست دسته‌های موجود در مقصد (برای انتخاب دستی)."""
        result: list[tuple[int, str]] = []
        page = 1
        while True:
            data = self._woo.get_json(
                "products/categories", params={"per_page": 100, "page": page}
            )
            if not isinstance(data, list) or not data:
                break
            for item in data:
                cid = item.get("id")
                if cid is not None:
                    result.append((int(cid), str(item.get("name", ""))))
            if len(data) < 100:
                break
            page += 1
        return result

    def _resolve_categories(self, categories) -> list[int]:
        # حالت «دستهٔ ثابت»: همهٔ محصولات در یک دستهٔ انتخابی مقصد
        if self._options.category_mode == "fixed" and self._options.default_category_id:
            return [int(self._options.default_category_id)]

        ids: list[int] = []
        for category in categories:
            if category.target_id:
                ids.append(int(category.target_id))
                continue
            cache_key = category.key()
            if cache_key in self._category_cache:
                ids.append(self._category_cache[cache_key])
                continue
            cid = self._find_or_create_category(category)
            if cid is not None:
                self._category_cache[cache_key] = cid
                ids.append(cid)
        return ids

    def _find_or_create_category(self, category) -> int | None:
        found = self._search_category(category)
        if found is not None:
            return found
        payload: dict[str, Any] = {"name": category.name}
        if category.slug:
            payload["slug"] = category.slug
        try:
            data = self._woo.request("POST", "products/categories", json=payload).json()
            return int(data.get("id")) if data.get("id") else None
        except ConnectorError:
            # احتمالاً term_exists؛ یک‌بار دیگر جست‌وجو می‌کنیم
            return self._search_category(category)

    def _search_category(self, category) -> int | None:
        data = self._woo.get_json(
            "products/categories", params={"search": category.name, "per_page": 20}
        )
        if isinstance(data, list):
            for item in data:
                if item.get("slug") == category.slug or item.get("name") == category.name:
                    return int(item.get("id"))
        return None

    def _build_images(self, product: Product) -> list[dict[str, Any]]:
        mode = self._options.image_mode
        if mode == "none":
            return []
        result: list[dict[str, Any]] = []
        for image in sorted(product.images, key=lambda i: i.position):
            if mode == "upload" and self._media is not None:
                media_id = self._media.upload_from_url(image.src, image.alt)
                result.append({"id": media_id})
            else:  # sideload یا upload بدون اعتبارنامهٔ رسانه
                result.append({"src": image.src, "alt": image.alt})
        return result

    def _has_price(self, product: Product) -> bool:
        """آیا محصول قیمتِ معتبر دارد؟ (نبودِ قیمت → «ناموجود» در مقصد).

        برای محصول variable، وجودِ قیمت در حداقل یک تنوع ملاک است.
        """
        if product.type == ProductType.VARIABLE:
            return any(normalize_price(v.regular_price) for v in product.variations)
        return bool(normalize_price(product.regular_price))

    def _build_payload(self, product: Product, category_ids, images) -> dict[str, Any]:
        status = self._options.default_status or product.status.value
        has_price = self._has_price(product)
        payload: dict[str, Any] = {
            "name": product.name,
            "type": product.type.value,
            "status": status,
            "description": product.description,
            "short_description": product.short_description,
            # بدون قیمت: مدیریت موجودی خاموش و وضعیت «ناموجود» تا مقصد قیمت اشتباه نزند
            "manage_stock": product.manage_stock if has_price else False,
            "stock_status": product.stock_status.value if has_price else "outofstock",
        }
        if product.type != ProductType.VARIABLE and has_price:
            # فقط قیمتِ معتبر را می‌فرستیم؛ ارسال رشتهٔ تهی باعث قیمتِ اشتباه در مقصد می‌شد
            payload["regular_price"] = normalize_price(product.regular_price)
            sale = normalize_price(product.sale_price)
            if sale:
                payload["sale_price"] = sale
        if product.sku:
            payload["sku"] = product.sku
        if has_price and product.stock_quantity is not None:
            payload["stock_quantity"] = product.stock_quantity
        if category_ids:
            payload["categories"] = [{"id": cid} for cid in category_ids]
        if images:
            payload["images"] = images
        attributes = self._build_attributes(product)
        if attributes:
            payload["attributes"] = attributes
        if product.tags:
            payload["tags"] = [{"name": tag.name} for tag in product.tags]
        return payload

    def _build_attributes(self, product: Product) -> list[dict[str, Any]]:
        result: list[dict[str, Any]] = []
        for index, attribute in enumerate(product.attributes):
            entry: dict[str, Any] = {
                "name": attribute.name,
                "visible": attribute.visible,
                "variation": attribute.variation,
                "options": attribute.options,
                "position": attribute.position or index,
            }
            if attribute.target_id:
                entry["id"] = int(attribute.target_id)
            result.append(entry)
        return result

    def _create_variations(self, parent_id: int, product: Product) -> None:
        for variation in product.variations:
            regular = normalize_price(variation.regular_price)
            payload: dict[str, Any] = {
                "manage_stock": variation.manage_stock if regular else False,
                "stock_status": variation.stock_status.value if regular else "outofstock",
                "attributes": [
                    {"name": name, "option": option}
                    for name, option in variation.attributes.items()
                ],
            }
            if regular:
                payload["regular_price"] = regular
                sale = normalize_price(variation.sale_price)
                if sale:
                    payload["sale_price"] = sale
            if variation.sku:
                payload["sku"] = variation.sku
            if regular and variation.stock_quantity is not None:
                payload["stock_quantity"] = variation.stock_quantity
            if variation.image and self._options.image_mode != "none":
                if self._options.image_mode == "upload" and self._media is not None:
                    try:
                        payload["image"] = {"id": self._media.upload_from_url(variation.image.src)}
                    except ConnectorError:
                        pass
                else:
                    payload["image"] = {"src": variation.image.src}
            self._woo.request("POST", f"products/{parent_id}/variations", json=payload)

    def close(self) -> None:
        self._woo.close()
        if self._media is not None:
            self._media.close()
