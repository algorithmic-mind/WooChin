"""Worker دریافت دسته‌های مقصد در ترد جدا."""

from __future__ import annotations

from collections.abc import Callable

from PyQt6.QtCore import QThread, pyqtSignal

from woochin.core.connectors.base import ConnectorError
from woochin.core.connectors.target.base import TargetConnector

TargetFactory = Callable[[], TargetConnector]


class CategoriesWorker(QThread):
    """دریافت فهرست دسته‌های مقصد بدون فریزکردن UI."""

    finished_result = pyqtSignal(object)  # list[tuple[int, str]]
    failed = pyqtSignal(str)

    def __init__(self, target_factory: TargetFactory) -> None:
        super().__init__()
        self._factory = target_factory

    def run(self) -> None:
        target: TargetConnector | None = None
        try:
            target = self._factory()
            self.finished_result.emit(target.fetch_categories())
        except ConnectorError as exc:
            self.failed.emit(exc.user_message)
        except Exception as exc:  # noqa: BLE001
            self.failed.emit(f"خطا در دریافت دسته‌های مقصد: {exc}")
        finally:
            if target is not None:
                target.close()
