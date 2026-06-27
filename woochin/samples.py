"""دادهٔ نمونهٔ خام REST API ووکامرس برای حالت دمو و تست.

ساختار این دیکشنری‌ها دقیقاً مطابق خروجی واقعی ``/wp-json/wc/v3/products`` است
تا نرمالایزر را به‌صورت واقع‌گرایانه بیازماید.
"""

from __future__ import annotations

from typing import Any

_SIMPLE_TSHIRT: dict[str, Any] = {
    "id": 101,
    "name": "تی‌شرت ساده نخی",
    "slug": "simple-cotton-tshirt",
    "sku": "TSH-001",
    "type": "simple",
    "status": "publish",
    "permalink": "https://demo-source.example/product/simple-cotton-tshirt",
    "description": "<p>تی‌شرت نخی با کیفیت بالا، مناسب استفادهٔ روزمره.</p>",
    "short_description": "<p>۱۰۰٪ پنبه</p>",
    "regular_price": "350000",
    "sale_price": "299000",
    "stock_status": "instock",
    "stock_quantity": 42,
    "manage_stock": True,
    "categories": [
        {"id": 15, "name": "پوشاک", "slug": "clothing"},
        {"id": 18, "name": "تی‌شرت", "slug": "tshirts"},
    ],
    "tags": [{"id": 30, "name": "نخی", "slug": "cotton"}],
    "attributes": [
        {"id": 0, "name": "جنس", "position": 0, "visible": True, "variation": False, "options": ["پنبه"]}
    ],
    "images": [
        {"id": 201, "src": "https://demo-source.example/img/tshirt-1.jpg", "alt": "نمای جلو", "position": 0},
        {"id": 202, "src": "https://demo-source.example/img/tshirt-2.jpg", "alt": "نمای پشت", "position": 1},
    ],
    "meta_data": [{"id": 1, "key": "_brand", "value": "WooChin"}],
}

_VARIABLE_TSHIRT: dict[str, Any] = {
    "id": 102,
    "name": "تی‌شرت رنگی (متنوع)",
    "slug": "variable-color-tshirt",
    "sku": "TSH-VAR",
    "type": "variable",
    "status": "publish",
    "permalink": "https://demo-source.example/product/variable-color-tshirt",
    "description": "<p>تی‌شرت در رنگ‌ها و سایزهای مختلف.</p>",
    "short_description": "<p>انتخاب رنگ و سایز</p>",
    "regular_price": "",
    "sale_price": "",
    "stock_status": "instock",
    "manage_stock": False,
    "categories": [{"id": 18, "name": "تی‌شرت", "slug": "tshirts"}],
    "tags": [],
    "attributes": [
        {
            "id": 1,
            "name": "رنگ",
            "slug": "pa_color",
            "position": 0,
            "visible": True,
            "variation": True,
            "options": ["قرمز", "آبی"],
        },
        {
            "id": 2,
            "name": "سایز",
            "slug": "pa_size",
            "position": 1,
            "visible": True,
            "variation": True,
            "options": ["M", "L"],
        },
    ],
    "images": [
        {"id": 210, "src": "https://demo-source.example/img/color-tshirt.jpg", "alt": "تی‌شرت رنگی", "position": 0}
    ],
    "meta_data": [],
}

_VARIABLE_TSHIRT_VARIATIONS: list[dict[str, Any]] = [
    {
        "id": 1021,
        "sku": "TSH-VAR-RED-M",
        "regular_price": "320000",
        "sale_price": "",
        "stock_status": "instock",
        "stock_quantity": 10,
        "manage_stock": True,
        "attributes": [{"name": "رنگ", "option": "قرمز"}, {"name": "سایز", "option": "M"}],
        "image": {"id": 211, "src": "https://demo-source.example/img/red-m.jpg", "alt": "قرمز M"},
    },
    {
        "id": 1022,
        "sku": "TSH-VAR-BLUE-L",
        "regular_price": "340000",
        "sale_price": "310000",
        "stock_status": "instock",
        "stock_quantity": 5,
        "manage_stock": True,
        "attributes": [{"name": "رنگ", "option": "آبی"}, {"name": "سایز", "option": "L"}],
        "image": {"id": 212, "src": "https://demo-source.example/img/blue-l.jpg", "alt": "آبی L"},
    },
]

_SIMPLE_BOOK: dict[str, Any] = {
    "id": 103,
    "name": "کتاب آموزش پایتون",
    "slug": "python-book",
    "sku": "BOOK-PY",
    "type": "simple",
    "status": "publish",
    "permalink": "https://demo-source.example/product/python-book",
    "description": "<p>راهنمای جامع برنامه‌نویسی پایتون.</p>",
    "short_description": "<p>چاپ جدید</p>",
    "regular_price": "180000",
    "sale_price": "",
    "stock_status": "outofstock",
    "stock_quantity": 0,
    "manage_stock": True,
    "categories": [{"id": 25, "name": "کتاب", "slug": "books"}],
    "tags": [{"id": 40, "name": "برنامه‌نویسی", "slug": "programming"}],
    "attributes": [],
    "images": [
        {"id": 220, "src": "https://demo-source.example/img/python-book.jpg", "alt": "جلد کتاب", "position": 0}
    ],
    "meta_data": [{"id": 2, "key": "_isbn", "value": "978-600-000-000"}],
}


def sample_raw_products() -> list[tuple[dict[str, Any], list[dict[str, Any]]]]:
    """فهرست (محصول خام، لیست تنوع‌های خام) برای تغذیهٔ نرمالایزر."""
    return [
        (_SIMPLE_TSHIRT, []),
        (_VARIABLE_TSHIRT, _VARIABLE_TSHIRT_VARIATIONS),
        (_SIMPLE_BOOK, []),
    ]
