"""مدیریت اتصال SQLite و چرخهٔ عمر session."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from .models import Base


@event.listens_for(Engine, "connect")
def _enable_sqlite_fk(dbapi_connection, _record) -> None:  # type: ignore[no-untyped-def]
    """فعال‌سازی کلید خارجی در SQLite (لازم برای حذف آبشاری)."""
    try:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()
    except Exception:  # noqa: BLE001 - درایورهای غیر SQLite
        pass


class Database:
    """پوشش روی موتور SQLAlchemy با مدیریت آسان session."""

    def __init__(self, engine: Engine) -> None:
        self.engine = engine
        self._session_factory = sessionmaker(bind=engine, expire_on_commit=False)
        self.create_all()

    # ── سازنده‌ها ───────────────────────────────────────────────
    @classmethod
    def from_path(cls, path: str | Path) -> "Database":
        engine = create_engine(f"sqlite:///{path}", future=True)
        return cls(engine)

    @classmethod
    def in_memory(cls) -> "Database":
        """پایگاه‌دادهٔ موقت در حافظه (برای تست)."""
        engine = create_engine(
            "sqlite://",
            future=True,
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        return cls(engine)

    @classmethod
    def default(cls) -> "Database":
        """پایگاه‌دادهٔ پیش‌فرض در پوشهٔ دادهٔ برنامه."""
        from woochin.config import get_settings

        paths, _ = get_settings()
        return cls.from_path(paths.db_path)

    # ── چرخهٔ عمر ───────────────────────────────────────────────
    def create_all(self) -> None:
        Base.metadata.create_all(self.engine)

    @contextmanager
    def session(self) -> Iterator[Session]:
        """یک واحد کار با commit/rollback خودکار."""
        session = self._session_factory()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def dispose(self) -> None:
        self.engine.dispose()
