"""Repositoryها: واسط تمیز بین منطق برنامه و ORM."""

from __future__ import annotations

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from woochin.core.mapping.models import MappingProfile
from woochin.core.models import Product

from .models import CachedProduct, ImportItem, MappingProfileRecord, Project, ProjectKind


def row_to_product(row: CachedProduct) -> Product:
    """بازسازی مدل یکپارچهٔ ``Product`` از ردیف کش‌شده."""
    return Product.model_validate(row.payload)


class ProjectRepository:
    """عملیات روی پروژه‌ها."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def create(
        self,
        name: str,
        *,
        kind: ProjectKind = ProjectKind.EXTRACTION,
        source_type: str = "",
        base_url: str = "",
        notes: str = "",
    ) -> Project:
        project = Project(
            name=name,
            kind=kind.value,
            source_type=source_type,
            base_url=base_url,
            notes=notes,
        )
        self.session.add(project)
        self.session.flush()  # تا id مقداردهی شود
        return project

    def get(self, project_id: int) -> Project | None:
        return self.session.get(Project, project_id)

    def list(self) -> list[Project]:
        stmt = select(Project).order_by(Project.created_at.desc())
        return list(self.session.execute(stmt).scalars())

    def rename(self, project_id: int, new_name: str) -> bool:
        project = self.get(project_id)
        if project is None:
            return False
        project.name = new_name
        return True

    def delete(self, project_id: int) -> bool:
        """حذف کامل پروژه و تمام محصولات کش‌شدهٔ آن (آبشاری)."""
        project = self.get(project_id)
        if project is None:
            return False
        self.session.delete(project)
        return True

    def product_count(self, project_id: int) -> int:
        stmt = select(func.count(CachedProduct.id)).where(
            CachedProduct.project_id == project_id
        )
        return int(self.session.execute(stmt).scalar_one())


class ProductRepository:
    """عملیات روی محصولات کش‌شدهٔ یک پروژه."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def upsert_many(self, project_id: int, products: list[Product]) -> tuple[int, int]:
        """درج/به‌روزرسانی دسته‌ای. خروجی: (تعداد درج، تعداد به‌روزرسانی)."""
        inserted = updated = 0
        for product in products:
            key = product.identity_key()
            payload = product.model_dump(mode="json")
            thumb = product.featured_image.src if product.featured_image else ""

            existing = self.session.execute(
                select(CachedProduct).where(
                    CachedProduct.project_id == project_id,
                    CachedProduct.identity_key == key,
                )
            ).scalar_one_or_none()

            if existing is not None:
                existing.payload = payload
                existing.source_id = product.source_id
                existing.sku = product.sku
                existing.name = product.name
                existing.slug = product.slug
                existing.type = product.type.value
                existing.status = product.status.value
                existing.regular_price = product.regular_price
                existing.sale_price = product.sale_price
                existing.thumbnail = thumb
                updated += 1
            else:
                self.session.add(
                    CachedProduct(
                        project_id=project_id,
                        identity_key=key,
                        source_id=product.source_id,
                        sku=product.sku,
                        name=product.name,
                        slug=product.slug,
                        type=product.type.value,
                        status=product.status.value,
                        regular_price=product.regular_price,
                        sale_price=product.sale_price,
                        thumbnail=thumb,
                        payload=payload,
                    )
                )
                inserted += 1
        self.session.flush()
        return inserted, updated

    def get(self, item_id: int) -> CachedProduct | None:
        return self.session.get(CachedProduct, item_id)

    def update_product(self, item_id: int, product: Product) -> bool:
        """به‌روزرسانی یک محصول کش‌شده با مدل ویرایش‌شده (مثلاً پس از ویرایش با AI)."""
        row = self.session.get(CachedProduct, item_id)
        if row is None:
            return False
        row.payload = product.model_dump(mode="json")
        row.name = product.name
        row.sku = product.sku
        row.slug = product.slug
        row.type = product.type.value
        row.status = product.status.value
        row.regular_price = product.regular_price
        row.sale_price = product.sale_price
        row.thumbnail = product.featured_image.src if product.featured_image else ""
        self.session.flush()
        return True

    def list_rows(
        self, project_id: int, *, search: str | None = None, limit: int | None = None
    ) -> list[CachedProduct]:
        stmt = select(CachedProduct).where(CachedProduct.project_id == project_id)
        if search:
            like = f"%{search}%"
            stmt = stmt.where(CachedProduct.name.ilike(like) | CachedProduct.sku.ilike(like))
        stmt = stmt.order_by(CachedProduct.id)
        if limit:
            stmt = stmt.limit(limit)
        return list(self.session.execute(stmt).scalars())

    def count(self, project_id: int) -> int:
        stmt = select(func.count(CachedProduct.id)).where(
            CachedProduct.project_id == project_id
        )
        return int(self.session.execute(stmt).scalar_one())

    def clear(self, project_id: int) -> int:
        """پاک‌سازی همهٔ محصولات یک پروژه (بدون حذف خود پروژه)."""
        result = self.session.execute(
            delete(CachedProduct).where(CachedProduct.project_id == project_id)
        )
        return int(result.rowcount or 0)


class MappingProfileRepository:
    """ذخیره و بازیابی پروفایل‌های نگاشت (فاز ۳)."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def save(self, profile: MappingProfile) -> MappingProfileRecord:
        """ذخیره یا به‌روزرسانی پروفایل بر اساس نام (یکتا)."""
        payload = profile.model_dump(mode="json")
        record = self.session.execute(
            select(MappingProfileRecord).where(MappingProfileRecord.name == profile.name)
        ).scalar_one_or_none()
        if record is not None:
            record.payload = payload
        else:
            record = MappingProfileRecord(name=profile.name, payload=payload)
            self.session.add(record)
        self.session.flush()
        return record

    def list_names(self) -> list[str]:
        stmt = select(MappingProfileRecord.name).order_by(MappingProfileRecord.name)
        return list(self.session.execute(stmt).scalars())

    def load(self, name: str) -> MappingProfile | None:
        record = self.session.execute(
            select(MappingProfileRecord).where(MappingProfileRecord.name == name)
        ).scalar_one_or_none()
        if record is None:
            return None
        return MappingProfile.model_validate(record.payload)

    def delete(self, name: str) -> bool:
        result = self.session.execute(
            delete(MappingProfileRecord).where(MappingProfileRecord.name == name)
        )
        return bool(result.rowcount)


class ImportItemRepository:
    """صف ایمپورت با قابلیت resume (وضعیت هر محصول هنگام درج در مقصد)."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def ensure_items(self, project_id: int, items: list[tuple[str, str]]) -> int:
        """ساخت ردیف pending برای کلیدهای جدید. خروجی: تعداد افزوده‌شده."""
        existing = set(
            self.session.execute(
                select(ImportItem.identity_key).where(
                    ImportItem.source_project_id == project_id
                )
            ).scalars()
        )
        added = 0
        for key, name in items:
            if key in existing:
                continue
            self.session.add(
                ImportItem(source_project_id=project_id, identity_key=key, name=name)
            )
            added += 1
        self.session.flush()
        return added

    def pending_keys(self, project_id: int, *, include_failed: bool = True) -> list[str]:
        statuses = ["pending"] + (["failed"] if include_failed else [])
        stmt = select(ImportItem.identity_key).where(
            ImportItem.source_project_id == project_id,
            ImportItem.status.in_(statuses),
        )
        return list(self.session.execute(stmt).scalars())

    def set_status(
        self,
        project_id: int,
        key: str,
        *,
        status: str,
        action: str = "",
        target_id: int | None = None,
        message: str = "",
    ) -> None:
        item = self.session.execute(
            select(ImportItem).where(
                ImportItem.source_project_id == project_id,
                ImportItem.identity_key == key,
            )
        ).scalar_one_or_none()
        if item is None:
            item = ImportItem(source_project_id=project_id, identity_key=key)
            self.session.add(item)
        item.status = status
        item.action = action
        item.target_id = target_id
        item.message = message
        self.session.flush()

    def summary(self, project_id: int) -> dict[str, int]:
        rows = self.session.execute(
            select(ImportItem.status, func.count(ImportItem.id))
            .where(ImportItem.source_project_id == project_id)
            .group_by(ImportItem.status)
        ).all()
        return {status: int(count) for status, count in rows}

    def reset(self, project_id: int) -> int:
        result = self.session.execute(
            delete(ImportItem).where(ImportItem.source_project_id == project_id)
        )
        return int(result.rowcount or 0)
