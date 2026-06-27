"""موتور خط لولهٔ استخراج: واکشی → نرمال‌سازی → کش در SQLite.

از callback پیشرفت و ``threading.Event`` برای لغو استفاده می‌کند تا در فاز ۲
بدون تغییر به سیگنال/اسلات Qt و دکمهٔ «لغو» وصل شود.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, field

from woochin.core.connectors.base import ConnectorError, ProgressCallback, SourceConnector
from woochin.core.logging_config import get_job_logger, new_job_id
from woochin.core.models import Product
from woochin.core.pipeline.filters import ExtractionFilters
from woochin.core.storage.database import Database
from woochin.core.storage.repositories import ProductRepository


@dataclass
class ExtractionResult:
    """خلاصهٔ نتیجهٔ یک اجرای استخراج."""

    project_id: int
    job_id: str
    total_emitted: int = 0
    inserted: int = 0
    updated: int = 0
    cancelled: bool = False
    error: str | None = None
    errors: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.error is None


class ExtractionPipeline:
    """هماهنگ‌کنندهٔ استخراج برای یک پروژه."""

    def __init__(
        self,
        connector: SourceConnector,
        database: Database,
        *,
        batch_size: int = 50,
    ) -> None:
        self._connector = connector
        self._db = database
        self._batch_size = max(1, batch_size)

    def run(
        self,
        project_id: int,
        filters: ExtractionFilters | None = None,
        *,
        progress: ProgressCallback | None = None,
        cancel_event: threading.Event | None = None,
    ) -> ExtractionResult:
        job_id = new_job_id()
        log = get_job_logger("pipeline.extract", job_id)
        result = ExtractionResult(project_id=project_id, job_id=job_id)
        buffer: list[Product] = []

        log.info("شروع استخراج برای پروژهٔ %s با منبع «%s».", project_id, self._connector.name)

        try:
            for product in self._connector.iter_products(filters, progress):
                if cancel_event is not None and cancel_event.is_set():
                    result.cancelled = True
                    log.warning("استخراج به‌درخواست کاربر لغو شد.")
                    break

                buffer.append(product)
                result.total_emitted += 1

                if len(buffer) >= self._batch_size:
                    self._flush(project_id, buffer, result)
                    buffer.clear()

            if buffer:
                self._flush(project_id, buffer, result)
                buffer.clear()

        except ConnectorError as exc:
            result.error = exc.user_message
            result.errors.append(exc.user_message)
            log.error("خطای کانکتور: %s", exc)
        except Exception as exc:  # noqa: BLE001 - هیچ استثنای خامی به UI نرسد
            result.error = "خطای پیش‌بینی‌نشده هنگام استخراج رخ داد."
            result.errors.append(str(exc))
            log.exception("خطای پیش‌بینی‌نشده در استخراج.")

        log.info(
            "پایان استخراج: %d محصول (درج=%d، به‌روزرسانی=%d، لغو=%s).",
            result.total_emitted,
            result.inserted,
            result.updated,
            result.cancelled,
        )
        return result

    def _flush(self, project_id: int, buffer: list[Product], result: ExtractionResult) -> None:
        """نوشتن یک دسته در پایگاه‌داده."""
        with self._db.session() as session:
            repo = ProductRepository(session)
            inserted, updated = repo.upsert_many(project_id, buffer)
        result.inserted += inserted
        result.updated += updated
