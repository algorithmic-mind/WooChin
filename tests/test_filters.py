"""تست فیلترهای سمت کلاینت استخراج."""

from __future__ import annotations

from woochin.core.pipeline import ExtractionFilters


def test_price_filter_excludes_below_min(sample_products):
    flt = ExtractionFilters(min_price=300000)
    matched = [p.name for p in sample_products if flt.matches(p)]

    # تی‌شرت ساده (۲۹۹هزار) و کتاب (۱۸۰هزار) باید حذف شوند
    assert "تی‌شرت ساده نخی" not in matched
    assert "کتاب آموزش پایتون" not in matched
    # محصول متنوع قیمت تهی دارد → قابل ارزیابی نیست → نگه داشته می‌شود
    assert "تی‌شرت رنگی (متنوع)" in matched


def test_price_filter_range(sample_products):
    flt = ExtractionFilters(min_price=100000, max_price=200000)
    matched = [p.name for p in sample_products if flt.matches(p)]

    # کتاب (۱۸۰هزار) داخل بازه است؛ تی‌شرت ساده (۲۹۹هزار) خارج بازه و حذف می‌شود.
    # تی‌شرت متنوع قیمت تهی دارد (قیمت در تنوع‌هاست) → قابل ارزیابی نیست → نگه داشته می‌شود.
    assert "کتاب آموزش پایتون" in matched
    assert "تی‌شرت ساده نخی" not in matched
    assert "تی‌شرت رنگی (متنوع)" in matched


def test_stock_status_filter(sample_products):
    flt = ExtractionFilters(stock_status="outofstock")
    matched = [p for p in sample_products if flt.matches(p)]
    assert len(matched) == 1
    assert matched[0].name == "کتاب آموزش پایتون"


def test_category_slug_filter(sample_products):
    flt = ExtractionFilters(category_slug="books")
    matched = [p for p in sample_products if flt.matches(p)]
    assert len(matched) == 1
    assert matched[0].sku == "BOOK-PY"


def test_search_filter(sample_products):
    flt = ExtractionFilters(search="رنگی")
    matched = [p for p in sample_products if flt.matches(p)]
    assert len(matched) == 1
    assert matched[0].is_variable


def test_empty_filter_matches_all(sample_products):
    flt = ExtractionFilters()
    assert all(flt.matches(p) for p in sample_products)
