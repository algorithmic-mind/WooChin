"""تست‌های موتور نگاشت و ذخیرهٔ پروفایل (فاز ۳)."""

from __future__ import annotations

import pytest

from woochin.core.mapping import (
    AttributeMapping,
    CategoryMapping,
    MappingAction,
    MappingEngine,
    MappingProfile,
    TransformRules,
)
from woochin.core.models import (
    Attribute,
    Category,
    Image,
    Product,
    ProductStatus,
    ProductType,
    Variation,
)
from woochin.core.storage import Database, MappingProfileRepository


def _product() -> Product:
    return Product(
        name="کفش",
        sku="SKU1",
        regular_price="100000",
        sale_price="80000",
        status=ProductStatus.DRAFT,
        type=ProductType.VARIABLE,
        categories=[
            Category(name="کفش ورزشی", slug="sport-shoes"),
            Category(name="حذفی", slug="drop"),
        ],
        attributes=[Attribute(name="رنگ", options=["قرمز", "آبی"], variation=True)],
        variations=[Variation(regular_price="100000", sale_price="80000", attributes={"رنگ": "قرمز"})],
        images=[Image(src="a.jpg", position=0), Image(src="b.jpg", position=1)],
    )


def test_price_percent_adjustment_applies_to_product_and_variations():
    profile = MappingProfile(rules=TransformRules(price_adjust_percent=10))
    result = MappingEngine(profile).apply(_product())
    assert result.regular_price == "110000"
    assert result.sale_price == "88000"
    assert result.variations[0].regular_price == "110000"
    assert result.variations[0].sale_price == "88000"


def test_price_rounding():
    profile = MappingProfile(rules=TransformRules(price_adjust_percent=3.7, price_round=1000))
    result = MappingEngine(profile).apply(_product())
    # 100000 * 1.037 = 103700 → گردشده به مضرب 1000 = 104000
    assert result.regular_price == "104000"


def test_name_prefix_suffix_and_sku_prefix():
    profile = MappingProfile(
        rules=TransformRules(name_prefix="[نو] ", name_suffix=" ⭐", sku_prefix="WC-")
    )
    result = MappingEngine(profile).apply(_product())
    assert result.name == "[نو] کفش ⭐"
    assert result.sku == "WC-SKU1"


def test_status_override():
    profile = MappingProfile(rules=TransformRules(status_override="publish"))
    result = MappingEngine(profile).apply(_product())
    assert result.status == ProductStatus.PUBLISH


def test_category_skip_and_rename_with_target_id():
    profile = MappingProfile(
        categories=[
            CategoryMapping(source_key="drop", action=MappingAction.SKIP),
            CategoryMapping(
                source_key="sport-shoes",
                action=MappingAction.MAP,
                target_name="Sport",
                target_id=42,
            ),
        ]
    )
    result = MappingEngine(profile).apply(_product())
    assert len(result.categories) == 1
    assert result.categories[0].name == "Sport"
    assert result.categories[0].target_id == 42


def test_attribute_skip_removes_attribute():
    profile = MappingProfile(
        attributes=[AttributeMapping(source_key="رنگ", action=MappingAction.SKIP)]
    )
    result = MappingEngine(profile).apply(_product())
    assert result.attributes == []


def test_drop_images_and_skip_first_image():
    dropped = MappingEngine(MappingProfile(rules=TransformRules(drop_images=True))).apply(_product())
    assert dropped.images == []

    skipped = MappingEngine(MappingProfile(rules=TransformRules(skip_first_image=True))).apply(_product())
    assert len(skipped.images) == 1
    assert skipped.images[0].src == "b.jpg"
    assert skipped.images[0].position == 0


def test_engine_does_not_mutate_original():
    product = _product()
    MappingEngine(MappingProfile(rules=TransformRules(name_prefix="X"))).apply(product)
    assert product.name == "کفش"  # محصول اصلی دست‌نخورده


def test_profile_save_and_load_roundtrip():
    db = Database.in_memory()
    profile = MappingProfile(
        name="پروفایل تست",
        categories=[CategoryMapping(source_key="a", action=MappingAction.SKIP)],
        rules=TransformRules(price_adjust_percent=15, name_prefix="P-"),
    )
    with db.session() as session:
        MappingProfileRepository(session).save(profile)
    with db.session() as session:
        repo = MappingProfileRepository(session)
        assert repo.list_names() == ["پروفایل تست"]
        loaded = repo.load("پروفایل تست")
    assert loaded is not None
    assert loaded.rules.price_adjust_percent == 15
    assert loaded.categories[0].action == MappingAction.SKIP


def test_profile_save_is_upsert_by_name():
    db = Database.in_memory()
    with db.session() as session:
        repo = MappingProfileRepository(session)
        repo.save(MappingProfile(name="یک", rules=TransformRules(name_prefix="A")))
        repo.save(MappingProfile(name="یک", rules=TransformRules(name_prefix="B")))
    with db.session() as session:
        repo = MappingProfileRepository(session)
        assert repo.list_names() == ["یک"]
        assert repo.load("یک").rules.name_prefix == "B"
