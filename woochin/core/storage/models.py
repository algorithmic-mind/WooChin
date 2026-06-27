"""مدل‌های ORM (SQLAlchemy 2.0).

مفهوم محوری ``Project`` است: هر استخراج یا import یک پروژه محسوب می‌شود و
محصولات کش‌شده با رابطهٔ ``cascade delete`` به آن وصل‌اند؛ پس حذف یک پروژه،
تمام داده‌های مرتبط را پاک می‌کند (طبق درخواست).
"""

from __future__ import annotations

import enum
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import ForeignKey, JSON, String, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    """پایهٔ مشترک همهٔ مدل‌های ORM."""


class ProjectKind(str, enum.Enum):
    """نوع پروژه."""

    EXTRACTION = "extraction"  # استخراج از مبدأ
    IMPORT = "import"          # درج معکوس در مقصد


class Project(Base):
    """یک پروژهٔ استخراج یا import."""

    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    kind: Mapped[str] = mapped_column(String(20), default=ProjectKind.EXTRACTION.value)
    source_type: Mapped[str] = mapped_column(String(30), default="")  # api | scraper | woo_api
    base_url: Mapped[str] = mapped_column(String(500), default="")
    notes: Mapped[str] = mapped_column(default="")
    status: Mapped[str] = mapped_column(String(20), default="active")
    created_at: Mapped[datetime] = mapped_column(default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(default=_utcnow, onupdate=_utcnow)

    products: Mapped[list["CachedProduct"]] = relationship(
        back_populates="project",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Project id={self.id} name={self.name!r} kind={self.kind}>"


class CachedProduct(Base):
    """یک محصول نرمال‌شدهٔ کش‌شده. ``payload`` کل ``Product`` به‌صورت JSON است."""

    __tablename__ = "cached_products"
    __table_args__ = (
        UniqueConstraint("project_id", "identity_key", name="uq_project_identity"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )

    # ستون‌های تخت برای نمایش سریع در جدول UI و جست‌وجو
    source_id: Mapped[int | None] = mapped_column(default=None)
    sku: Mapped[str] = mapped_column(String(120), default="", index=True)
    name: Mapped[str] = mapped_column(String(400), default="")
    slug: Mapped[str] = mapped_column(String(400), default="")
    type: Mapped[str] = mapped_column(String(20), default="simple")
    status: Mapped[str] = mapped_column(String(20), default="publish")
    regular_price: Mapped[str] = mapped_column(String(40), default="")
    sale_price: Mapped[str] = mapped_column(String(40), default="")
    thumbnail: Mapped[str] = mapped_column(String(800), default="")
    identity_key: Mapped[str] = mapped_column(String(400), default="", index=True)

    # نمایش کامل مدل یکپارچه
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)

    created_at: Mapped[datetime] = mapped_column(default=_utcnow)

    project: Mapped["Project"] = relationship(back_populates="products")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<CachedProduct id={self.id} name={self.name!r}>"


class ImportItem(Base):
    """آیتم صف ایمپورت (برای resume). وضعیت هر محصول هنگام درج در مقصد."""

    __tablename__ = "import_items"
    __table_args__ = (
        UniqueConstraint("source_project_id", "identity_key", name="uq_import_identity"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    source_project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    identity_key: Mapped[str] = mapped_column(String(400), index=True)
    name: Mapped[str] = mapped_column(String(400), default="")
    status: Mapped[str] = mapped_column(String(20), default="pending")  # pending|success|failed|skipped
    action: Mapped[str] = mapped_column(String(20), default="")  # created|updated|skipped|failed
    target_id: Mapped[int | None] = mapped_column(default=None)
    message: Mapped[str] = mapped_column(default="")
    updated_at: Mapped[datetime] = mapped_column(default=_utcnow, onupdate=_utcnow)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<ImportItem key={self.identity_key!r} status={self.status}>"


class MappingProfileRecord(Base):
    """پروفایل نگاشت ذخیره‌شده (کل ``MappingProfile`` به‌صورت JSON)."""

    __tablename__ = "mapping_profiles"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), unique=True, index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(default=_utcnow, onupdate=_utcnow)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<MappingProfileRecord name={self.name!r}>"
