"""تست‌های import معکوس (فاز ۴) — بدون شبکه، با مقصد و کلاینت ساختگی."""

from __future__ import annotations

from woochin.core.connectors.base import ConnectionResult
from woochin.core.connectors.source import normalize_api_product
from woochin.core.connectors.target import ImportOptions, WooApiTarget
from woochin.core.connectors.target.base import ImportOutcome, TargetConnector
from woochin.core.models import Attribute, Category, Image, Product, ProductType, Variation
from woochin.core.pipeline import ImportPipeline
from woochin.core.storage import (
    Database,
    ImportItemRepository,
    ProductRepository,
    ProjectRepository,
)
from woochin.samples import sample_raw_products


# ── مقصد ساختگی برای تست خط لوله ───────────────────────────────
class FakeTarget(TargetConnector):
    def __init__(self, fail_keys: set[str] | None = None) -> None:
        self.imported: list[str] = []
        self.fail_keys = set(fail_keys or [])

    def test_connection(self) -> ConnectionResult:
        return ConnectionResult(ok=True, message="ok")

    def import_product(self, product: Product) -> ImportOutcome:
        key = product.identity_key()
        self.imported.append(key)
        if key in self.fail_keys:
            return ImportOutcome(success=False, source_key=key, action="failed", message="boom")
        return ImportOutcome(success=True, source_key=key, target_id=1, action="created", message="ok")


# ── کلاینت ووکامرس ساختگی برای تست payload ─────────────────────
class FakeResponse:
    def __init__(self, data: dict) -> None:
        self._data = data

    def json(self) -> dict:
        return self._data


class FakeWooClient:
    def __init__(self) -> None:
        self.calls: list[tuple] = []
        self._next_id = 100

    def get_json(self, endpoint: str, *, params=None):
        self.calls.append(("GET", endpoint, params, None))
        return []  # بدون SKU موجود، بدون دستهٔ موجود

    def request(self, method: str, endpoint: str, *, params=None, json=None):
        self.calls.append((method, endpoint, params, json))
        self._next_id += 1
        return FakeResponse({"id": self._next_id})

    def close(self) -> None:
        pass


def _seed_project(db: Database) -> tuple[int, list[Product]]:
    products = [normalize_api_product(raw, var) for raw, var in sample_raw_products()]
    with db.session() as session:
        pid = ProjectRepository(session).create("p").id
        ProductRepository(session).upsert_many(pid, products)
    return pid, products


def test_pipeline_imports_all_and_records_status():
    db = Database.in_memory()
    pid, products = _seed_project(db)
    result = ImportPipeline(FakeTarget(), db, pid).run()
    assert result.total == len(products)
    assert result.created == len(products)
    assert result.failed == 0
    with db.session() as session:
        summary = ImportItemRepository(session).summary(pid)
    assert summary.get("success") == len(products)


def test_pipeline_resume_processes_only_failed():
    db = Database.in_memory()
    pid, products = _seed_project(db)
    keys = [p.identity_key() for p in products]
    fail_key = keys[1]

    first = ImportPipeline(FakeTarget(fail_keys={fail_key}), db, pid).run()
    assert first.failed == 1
    assert first.created == len(products) - 1

    second_target = FakeTarget()
    second = ImportPipeline(second_target, db, pid).run()
    assert second.total == 1
    assert second_target.imported == [fail_key]
    assert second.created == 1

    with db.session() as session:
        summary = ImportItemRepository(session).summary(pid)
    assert summary.get("success") == len(products)


def test_only_keys_limits_import():
    db = Database.in_memory()
    pid, products = _seed_project(db)
    target = FakeTarget()
    only = [products[0].identity_key()]
    result = ImportPipeline(target, db, pid).run(only_keys=only)
    assert result.total == 1
    assert target.imported == only


def test_woo_target_builds_simple_payload_sideload():
    client = FakeWooClient()
    target = WooApiTarget(client, media=None, options=ImportOptions(image_mode="sideload", duplicate_mode="create"))
    product = Product(
        name="کفش",
        sku="SKU1",
        regular_price="100000",
        categories=[Category(name="کفش", slug="shoes")],
        images=[Image(src="https://x/a.jpg", position=0)],
    )
    outcome = target.import_product(product)
    assert outcome.success and outcome.action == "created"

    post = next(c for c in client.calls if c[0] == "POST" and c[1] == "products")
    payload = post[3]
    assert payload["sku"] == "SKU1"
    assert payload["regular_price"] == "100000"
    assert payload["images"][0]["src"] == "https://x/a.jpg"
    assert payload["categories"][0]["id"]  # دسته ساخته و شناسه‌اش پیوست شد


def test_woo_target_variable_creates_variations():
    client = FakeWooClient()
    target = WooApiTarget(client, media=None, options=ImportOptions(image_mode="none", duplicate_mode="create"))
    product = Product(
        name="تی‌شرت",
        sku="TS",
        type=ProductType.VARIABLE,
        attributes=[Attribute(name="رنگ", options=["قرمز", "آبی"], variation=True)],
        variations=[
            Variation(sku="TS-R", regular_price="50000", attributes={"رنگ": "قرمز"}),
            Variation(sku="TS-B", regular_price="50000", attributes={"رنگ": "آبی"}),
        ],
    )
    outcome = target.import_product(product)
    assert outcome.success
    variation_calls = [c for c in client.calls if c[0] == "POST" and c[1].endswith("/variations")]
    assert len(variation_calls) == 2
    # محصول variable نباید قیمت در سطح والد بفرستد
    parent = next(c for c in client.calls if c[0] == "POST" and c[1] == "products")
    assert "regular_price" not in parent[3]


def test_no_price_product_marked_out_of_stock():
    """محصول بدون قیمت: قیمت ارسال نشود و وضعیت «ناموجود» ثبت شود."""
    client = FakeWooClient()
    target = WooApiTarget(client, media=None, options=ImportOptions(duplicate_mode="create"))
    target.import_product(Product(name="بی‌قیمت", sku="NP"))  # بدون regular_price
    payload = next(c for c in client.calls if c[0] == "POST" and c[1] == "products")[3]
    assert "regular_price" not in payload
    assert "sale_price" not in payload
    assert payload["stock_status"] == "outofstock"
    assert payload["manage_stock"] is False


def test_priced_product_keeps_in_stock():
    client = FakeWooClient()
    target = WooApiTarget(client, media=None, options=ImportOptions(duplicate_mode="create"))
    target.import_product(Product(name="باقیمت", sku="P", regular_price="5000"))
    payload = next(c for c in client.calls if c[0] == "POST" and c[1] == "products")[3]
    assert payload["regular_price"] == "5000"
    assert payload["stock_status"] == "instock"


def test_no_price_variation_marked_out_of_stock():
    client = FakeWooClient()
    target = WooApiTarget(client, media=None, options=ImportOptions(image_mode="none", duplicate_mode="create"))
    product = Product(
        name="تی‌شرت",
        sku="V",
        type=ProductType.VARIABLE,
        attributes=[Attribute(name="رنگ", options=["قرمز", "آبی"], variation=True)],
        variations=[
            Variation(sku="V-R", regular_price="5000", attributes={"رنگ": "قرمز"}),
            Variation(sku="V-B", regular_price="", attributes={"رنگ": "آبی"}),  # بدون قیمت
        ],
    )
    target.import_product(product)
    var_calls = [c for c in client.calls if c[0] == "POST" and c[1].endswith("/variations")]
    assert len(var_calls) == 2
    priced, no_price = var_calls[0][3], var_calls[1][3]
    assert priced["regular_price"] == "5000" and priced["stock_status"] == "instock"
    assert "regular_price" not in no_price and no_price["stock_status"] == "outofstock"


def test_media_filename_is_ascii_safe():
    from woochin.core.connectors.target.media import _ascii_safe_filename

    name = _ascii_safe_filename("محصول-قرمز.jpg", "image/jpeg", "https://x/محصول-قرمز.jpg")
    name.encode("ascii")  # نباید خطا بدهد (ریشهٔ باگ ایمپورت)
    assert name.endswith(".jpg")

    name2 = _ascii_safe_filename("تصویر", "image/png", "https://x/abc")
    name2.encode("ascii")
    assert name2.endswith(".png")


def test_import_normalizes_dotted_thousand_price():
    """باگ کاربر: «90.000.000» باید ۹۰۰۰۰۰۰۰ ایمپورت شود، نه ۹۰٫۰."""
    client = FakeWooClient()
    target = WooApiTarget(client, media=None, options=ImportOptions(duplicate_mode="create"))
    product = Product(name="گران", sku="BIG", regular_price="90.000.000", sale_price="80.000.000")
    target.import_product(product)
    post = next(c for c in client.calls if c[0] == "POST" and c[1] == "products")
    assert post[3]["regular_price"] == "90000000"
    assert post[3]["sale_price"] == "80000000"


def test_fixed_destination_category():
    client = FakeWooClient()
    target = WooApiTarget(
        client,
        media=None,
        options=ImportOptions(category_mode="fixed", default_category_id=77, duplicate_mode="create"),
    )
    target.import_product(Product(name="x", sku="S", categories=[Category(name="src", slug="src")]))
    post = next(c for c in client.calls if c[0] == "POST" and c[1] == "products")
    assert post[3]["categories"] == [{"id": 77}]
    # نباید دستهٔ جدیدی ساخته باشد
    assert not any(c[0] == "POST" and c[1] == "products/categories" for c in client.calls)


def test_fetch_destination_categories():
    class CatClient(FakeWooClient):
        def get_json(self, endpoint, *, params=None):
            self.calls.append(("GET", endpoint, params, None))
            if endpoint == "products/categories" and params.get("page") == 1:
                return [{"id": 1, "name": "الف"}, {"id": 2, "name": "ب"}]
            return []

    target = WooApiTarget(CatClient(), media=None, options=ImportOptions())
    assert target.fetch_categories() == [(1, "الف"), (2, "ب")]


def test_woo_target_skips_existing_sku():
    class ExistingClient(FakeWooClient):
        def get_json(self, endpoint, *, params=None):
            self.calls.append(("GET", endpoint, params, None))
            if endpoint == "products" and params and params.get("sku"):
                return [{"id": 555}]
            return []

    client = ExistingClient()
    target = WooApiTarget(client, media=None, options=ImportOptions(duplicate_mode="skip"))
    product = Product(name="x", sku="DUP")
    outcome = target.import_product(product)
    assert outcome.action == "skipped"
    assert outcome.target_id == 555
    # نباید POST محصولی انجام شده باشد
    assert not any(c[0] == "POST" and c[1] == "products" for c in client.calls)
