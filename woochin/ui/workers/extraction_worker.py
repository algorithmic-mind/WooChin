"""Worker استخراج در ترد جدا (با پیشرفت زنده و امکان لغو)."""

from __future__ import annotations

import threading
from collections.abc import Callable

from PyQt6.QtCore import QThread, pyqtSignal

from woochin.core.connectors.base import SourceConnector
from woochin.core.pipeline import ExtractionFilters, ExtractionPipeline, ExtractionResult
from woochin.core.storage import Database

SourceFactory = Callable[[], SourceConnector]


class ExtractionWorker(QThread):
    """اجرای خط لولهٔ استخراج در پس‌زمینه.

    * ``progress`` → (انجام‌شده، کل یا None، پیام)
    * ``finished_result`` → شیء ``ExtractionResult``
    * ``failed`` → پیام خطای فارسی
    """

    progress = pyqtSignal(int, object, str)
    finished_result = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(
        self,
        source_factory: SourceFactory,
        database: Database,
        project_id: int,
        filters: ExtractionFilters,
    ) -> None:
        super().__init__()
        self._factory = source_factory
        self._database = database
        self._project_id = project_id
        self._filters = filters
        self._cancel_event = threading.Event()

    def cancel(self) -> None:
        """درخواست لغو امن (در مرز بین محصولات اعمال می‌شود)."""
        self._cancel_event.set()

    def run(self) -> None:
        source: SourceConnector | None = None
        try:
            source = self._factory()
            pipeline = ExtractionPipeline(source, self._database)

            def on_progress(done: int, total: int | None, message: str) -> None:
                self.progress.emit(done, total, message)

            result: ExtractionResult = pipeline.run(
                self._project_id,
                self._filters,
                progress=on_progress,
                cancel_event=self._cancel_event,
            )
            self.finished_result.emit(result)
        except Exception as exc:  # noqa: BLE001 - هیچ استثنای خامی به UI نرسد
            self.failed.emit(f"خطای پیش‌بینی‌نشده هنگام استخراج: {exc}")
        finally:
            if source is not None:
                source.close()
