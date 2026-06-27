"""تست لایهٔ ذخیره‌سازی: CRUD پروژه، upsert محصول و حذف آبشاری."""

from __future__ import annotations

from woochin.core.models import Product
from woochin.core.storage import (
    Database,
    ProductRepository,
    ProjectKind,
    ProjectRepository,
    row_to_product,
)


def test_update_product_persists_edits():
    db = Database.in_memory()
    with db.session() as session:
        pid = ProjectRepository(session).create("p").id
        ProductRepository(session).upsert_many(pid, [Product(name="قدیمی", sku="X", regular_price="1000")])
    with db.session() as session:
        repo = ProductRepository(session)
        row = repo.list_rows(pid)[0]
        product = row_to_product(row)
        product.name = "جدید"
        product.description = "<p>توضیح جدید</p>"
        assert repo.update_product(row.id, product) is True
    with db.session() as session:
        row = ProductRepository(session).list_rows(pid)[0]
        assert row.name == "جدید"
        assert row_to_product(row).description == "<p>توضیح جدید</p>"


def test_project_create_and_list():
    db = Database.in_memory()
    with db.session() as session:
        repo = ProjectRepository(session)
        repo.create("پروژه ۱", kind=ProjectKind.EXTRACTION, source_type="api")
        repo.create("پروژه ۲", kind=ProjectKind.IMPORT, source_type="woo_api")
    with db.session() as session:
        projects = ProjectRepository(session).list()
        assert len(projects) == 2
        assert {p.name for p in projects} == {"پروژه ۱", "پروژه ۲"}


def test_upsert_inserts_then_updates(sample_products):
    db = Database.in_memory()
    with db.session() as session:
        project_id = ProjectRepository(session).create("کش").id
        inserted, updated = ProductRepository(session).upsert_many(project_id, sample_products)
        assert inserted == 3
        assert updated == 0

    # اجرای دوباره → به‌روزرسانی به‌جای درج تکراری
    with db.session() as session:
        inserted, updated = ProductRepository(session).upsert_many(project_id, sample_products)
        assert inserted == 0
        assert updated == 3

    with db.session() as session:
        assert ProductRepository(session).count(project_id) == 3


def test_row_roundtrips_to_product(sample_products):
    db = Database.in_memory()
    with db.session() as session:
        project_id = ProjectRepository(session).create("کش").id
        ProductRepository(session).upsert_many(project_id, sample_products)
    with db.session() as session:
        rows = ProductRepository(session).list_rows(project_id)
        product = row_to_product(rows[0])
        assert product.name == sample_products[0].name
        assert product.type == sample_products[0].type


def test_search_rows(sample_products):
    db = Database.in_memory()
    with db.session() as session:
        project_id = ProjectRepository(session).create("کش").id
        ProductRepository(session).upsert_many(project_id, sample_products)
    with db.session() as session:
        rows = ProductRepository(session).list_rows(project_id, search="کتاب")
        assert len(rows) == 1
        assert "کتاب" in rows[0].name


def test_delete_project_cascades_products(sample_products):
    db = Database.in_memory()
    with db.session() as session:
        project_id = ProjectRepository(session).create("برای حذف").id
        ProductRepository(session).upsert_many(project_id, sample_products)

    with db.session() as session:
        assert ProductRepository(session).count(project_id) == 3
        ok = ProjectRepository(session).delete(project_id)
        assert ok is True

    # هم پروژه و هم محصولاتش باید رفته باشند
    with db.session() as session:
        assert ProjectRepository(session).get(project_id) is None
        assert ProductRepository(session).count(project_id) == 0


def test_clear_keeps_project(sample_products):
    db = Database.in_memory()
    with db.session() as session:
        project_id = ProjectRepository(session).create("پاک‌سازی").id
        ProductRepository(session).upsert_many(project_id, sample_products)
    with db.session() as session:
        removed = ProductRepository(session).clear(project_id)
        assert removed == 3
    with db.session() as session:
        assert ProjectRepository(session).get(project_id) is not None
        assert ProductRepository(session).count(project_id) == 0
