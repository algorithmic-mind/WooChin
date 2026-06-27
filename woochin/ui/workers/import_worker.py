"""Worker ایمپورت معکوس در ترد جدا (پیشرفت زنده + لغو)."""

from __future__ import annotations

import threading
from collections.abc import Callable

from PyQt6.QtCore import QThread, pyqtSignal

from woochin.core.connectors.target.base import TargetConnector
from woochin.core.mapping import MappingProfile
from woochin.core.pipeline import ImportPipeline, ImportResult
from woochin.core.storage import Database

TargetFactory = Callable[[], TargetConnector]


class ImportWorker(QThread):
    """اجرای خط لولهٔ ایمپورت در پس‌زمینه."""

    progress = pyqtSignal(int, object, str)
    finished_result = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(
        self,
        target_factory: TargetFactory,
        database: Database,
        source_project_id: int,
        *,
        mapping_profile: MappingProfile | None = None,
        only_keys: list[str] | None = None,
    ) -> None:
        super().__init__()
        self._factory = target_factory
        self._database = database
        self._project_id = source_project_id
        self._mapping_profile = mapping_profile
        self._only_keys = only_keys
        self._cancel_event = threading.Event()

    def cancel(self) -> None:
        self._cancel_event.set()

    def run(self) -> None:
        target: TargetConnector | None = None
        try:
            target = self._factory()
            pipeline = ImportPipeline(
                target,
                self._database,
                self._project_id,
                mapping_profile=self._mapping_profile,
            )

            def on_progress(done: int, total: int | None, message: str) -> None:
                self.progress.emit(done, total, message)

            result: ImportResult = pipeline.run(
                only_keys=self._only_keys,
                progress=on_progress,
                cancel_event=self._cancel_event,
            )
            self.finished_result.emit(result)
        except Exception as exc:  # noqa: BLE001 - هیچ استثنای خامی به UI نرسد
            self.failed.emit(f"خطای پیش‌بینی‌نشده هنگام ایمپورت: {exc}")
        finally:
            if target is not None:
                target.close()
