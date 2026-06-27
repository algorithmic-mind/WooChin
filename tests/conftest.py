"""پیکربندی مشترک تست‌ها."""

from __future__ import annotations

import pytest

from woochin.core.connectors.source import normalize_api_product
from woochin.core.models import Product
from woochin.samples import sample_raw_products


@pytest.fixture
def sample_products() -> list[Product]:
    """سه محصول نرمال‌شده از دادهٔ نمونه (ساده، متنوع، ناموجود)."""
    return [normalize_api_product(raw, variations) for raw, variations in sample_raw_products()]
