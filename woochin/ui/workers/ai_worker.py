"""Worker اجرای درخواست هوش مصنوعی در ترد جدا."""

from __future__ import annotations

from collections.abc import Callable

from PyQt6.QtCore import QThread, pyqtSignal

from woochin.core.ai import AIError


class AIWorker(QThread):
    """اجرای یک تابعِ تولیدمتن (که به سرویس AI وصل می‌شود) بدون فریزکردن UI."""

    finished_result = pyqtSignal(str)
    failed = pyqtSignal(str)

    def __init__(self, task: Callable[[], str]) -> None:
        super().__init__()
        self._task = task

    def run(self) -> None:
        try:
            self.finished_result.emit(self._task())
        except AIError as exc:
            self.failed.emit(exc.user_message)
        except Exception as exc:  # noqa: BLE001
            self.failed.emit(f"خطای هوش مصنوعی: {exc}")
