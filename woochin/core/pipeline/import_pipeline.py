"""خط لولهٔ import معکوس: نگاشت → درج در مقصد، با صف و قابلیت resume.

تلاش مجدد با backoff برای خطاهای موقت شبکه در لایهٔ ``WooHttpClient`` انجام می‌شود؛
این خط لوله وضعیت هر آیتم را در پایگاه‌داده ذخیره می‌کند تا در صورت قطع، اجرای
بعدی فقط آیتم‌های pending/failed را پردازش کند.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, field

from woochin.core.connectors.base import ProgressCallback
from woochin.core.connectors.target.base import TargetConnector
from woochin.core.logging_config import get_job_logger, new_job_id
from woochin.core.mapping import MappingEngine, MappingProfile
from woochin.core.storage.database import Database
from woochin.core.storage.repositories import (
    ImportItemRepository,
    ProductRepository,
    row_to_product,
)


@dataclass
class ImportResult:
    """خلاصهٔ نتیجهٔ یک اجرای ایمپورت."""

    source_project_id: int
    job_id: str
    total: int = 0
    created: int = 0
    updated: int = 0
    skipped: int = 0
    failed: int = 0
    cancelled: bool = False
    error: str | None = None
    errors: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.error is None


class ImportPipeline:
    """هماهنگ‌کنندهٔ درج محصولات یک پروژه در مقصد."""

    def __init__(
        self,
        target: TargetConnector,
        database: Database,
        source_project_id: int,
        *,
        mapping_profile: MappingProfile | None = None,
    ) -> None:
        self._target = target
        self._db = database
        self._project_id = source_project_id
        self._engine = MappingEngine(mapping_profile) if mapping_profile else None

    def run(
        self,
        *,
        only_keys: list[str] | None = None,
        progress: ProgressCallback | None = None,
        cancel_event: threading.Event | None = None,
    ) -> ImportResult:
        job_id = new_job_id()
        log = get_job_logger("pipeline.import", job_id)
        result = ImportResult(source_project_id=self._project_id, job_id=job_id)

        # بارگذاری محصولات پروژه
        with self._db.session() as session:
            rows = ProductRepository(session).list_rows(self._project_id)
            products = {row.identity_key: row_to_product(row) for row in rows}

        keys = list(products.keys())
        if only_keys is not None:
            wanted = set(only_keys)
            keys = [k for k in keys if k in wanted]

        # ثبت آیتم‌های صف و تعیین موارد باقی‌مانده (resume)
        with self._db.session() as session:
            repo = ImportItemRepository(session)
            repo.ensure_items(self._project_id, [(k, products[k].name) for k in keys])
            pending = set(repo.pending_keys(self._project_id))

        targets = [k for k in keys if k in pending]
        result.total = len(targets)
        log.info("شروع ایمپورت %d محصول برای پروژهٔ %s.", result.total, self._project_id)

        done = 0
        for key in targets:
            if cancel_event is not None and cancel_event.is_set():
                result.cancelled = True
                log.warning("ایمپورت به‌درخواست کاربر لغو شد.")
                break

            product = products.get(key)
            if product is None:
                continue
            if self._engine is not None:
                product = self._engine.apply(product)

            outcome = self._target.import_product(product)

            with self._db.session() as session:
                ImportItemRepository(session).set_status(
                    self._project_id,
                    key,
                    status="success" if outcome.success else "failed",
                    action=outcome.action,
                    target_id=outcome.target_id,
                    message=outcome.message,
                )

            if outcome.success:
                if outcome.action == "created":
                    result.created += 1
                elif outcome.action == "updated":
                    result.updated += 1
                elif outcome.action == "skipped":
                    result.skipped += 1
            else:
                result.failed += 1
                result.errors.append(outcome.message)

            done += 1
            if progress is not None:
                progress(done, result.total, f"{outcome.action or 'failed'}: {product.name}")

        log.info(
            "پایان ایمپورت: ساخت=%d، به‌روزرسانی=%d، رد=%d، ناموفق=%d، لغو=%s.",
            result.created, result.updated, result.skipped, result.failed, result.cancelled,
        )
        return result
