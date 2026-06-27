"""تست نرمال‌سازی دادهٔ خام ووکامرس به مدل ``Product``."""

from __future__ import annotations

from woochin.core.connectors.source import normalize_api_product
from woochin.core.models import ProductStatus, ProductType, StockStatus
from woochin.samples import sample_raw_products


def test_normalize_simple_product():
    raw, variations = sample_raw_products()[0]
    product = normalize_api_product(raw, variations)

    assert product.source_id == 101
    assert product.name == "تی‌شرت ساده نخی"
    assert product.sku == "TSH-001"
    assert product.type == ProductType.SIMPLE
    assert product.regular_price == "350000"
    assert product.sale_price == "299000"
    assert product.effective_price == "299000"  # قیمت حراج اولویت دارد
    assert product.stock_status == StockStatus.IN_STOCK
    assert product.stock_quantity == 42
    assert product.meta["_brand"] == "WooChin"


def test_normalize_categories_and_images():
    raw, variations = sample_raw_products()[0]
    product = normalize_api_product(raw, variations)

    assert len(product.categories) == 2
    assert {c.slug for c in product.categories} == {"clothing", "tshirts"}

    assert len(product.images) == 2
    assert product.featured_image is not None
    assert product.featured_image.position == 0
    assert len(product.gallery_images) == 1


def test_normalize_variable_product_with_variations():
    raw, variations = sample_raw_products()[1]
    product = normalize_api_product(raw, variations)

    assert product.is_variable
    assert product.type == ProductType.VARIABLE
    assert len(product.variations) == 2

    first = product.variations[0]
    assert first.sku == "TSH-VAR-RED-M"
    assert first.regular_price == "320000"
    assert first.attributes["رنگ"] == "قرمز"
    assert first.attributes["سایز"] == "M"
    assert first.image is not None

    # ویژگی‌های سراسری باید با taxonomy شناسایی شوند
    color_attr = next(a for a in product.attributes if a.name == "رنگ")
    assert color_attr.taxonomy == "pa_color"
    assert color_attr.is_global
    assert color_attr.variation is True


def test_normalize_out_of_stock_product():
    raw, variations = sample_raw_products()[2]
    product = normalize_api_product(raw, variations)

    assert product.stock_status == StockStatus.OUT_OF_STOCK
    assert product.stock_quantity == 0


def test_coerce_unknown_enum_values_to_defaults():
    raw = {
        "id": 999,
        "name": "محصول با دادهٔ خراب",
        "type": "something-weird",
        "status": "bogus",
        "stock_status": "???",
    }
    product = normalize_api_product(raw, [])

    assert product.type == ProductType.SIMPLE
    assert product.status == ProductStatus.PUBLISH
    assert product.stock_status == StockStatus.IN_STOCK


def test_normalize_handles_missing_optional_fields():
    raw = {"id": 5, "name": "حداقلی"}
    product = normalize_api_product(raw, [])

    assert product.name == "حداقلی"
    assert product.sku == ""
    assert product.categories == []
    assert product.images == []
    assert product.variations == []


def test_roundtrip_through_json():
    """مدل باید پس از serialize/deserialize یکسان بماند (برای کش SQLite)."""
    raw, variations = sample_raw_products()[1]
    product = normalize_api_product(raw, variations)

    from woochin.core.models import Product

    dumped = product.model_dump(mode="json")
    restored = Product.model_validate(dumped)

    assert restored.type == ProductType.VARIABLE
    assert len(restored.variations) == 2
    assert restored.variations[0].attributes == product.variations[0].attributes
