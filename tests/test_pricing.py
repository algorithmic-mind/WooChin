"""تست‌های نرمال‌سازی هوشمند قیمت."""

from __future__ import annotations

import pytest

from woochin.core.pricing import normalize_display_price, normalize_price


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("9000000", "9000000"),
        ("9000000.00", "9000000"),
        ("9000000.0000", "9000000"),
        ("90.000.000", "90000000"),   # باگ کاربر: نقطهٔ هزار نباید اعشار شود
        ("9.000.000", "9000000"),
        ("9,000,000", "9000000"),
        ("۹٬۰۰۰٬۰۰۰", "9000000"),      # ارقام و جداکنندهٔ فارسی
        ("9.000.000 تومان", "9000000"),
        ("19.99", "19.99"),           # اعشار واقعی حفظ شود
        ("1,234.56", "1234.56"),      # آمریکایی
        ("1.234,56", "1234.56"),      # اروپایی
        ("9.5", "9.5"),
        ("0", "0"),
        ("", ""),
        ("نامعلوم", ""),
        (None, ""),
    ],
)
def test_normalize_price(raw, expected):
    assert normalize_price(raw) == expected


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("9.000.000", "9000000"),
        ("9.000", "9000"),            # تهاجمی: تک‌جداکنندهٔ سه‌رقمی → هزار
        ("۹٬۰۰۰", "9000"),
        ("9,000", "9000"),
        ("100.000 تومان", "100000"),
        ("19.99", "19.99"),
        ("9.5", "9.5"),
    ],
)
def test_normalize_display_price(raw, expected):
    assert normalize_display_price(raw) == expected
