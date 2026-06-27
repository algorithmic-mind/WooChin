"""Worker تست اتصال در ترد جدا."""

from __future__ import annotations

from collections.abc import Callable

from PyQt6.QtCore import QThread, pyqtSignal

from woochin.core.connectors.base import ConnectorError, SourceConnector

SourceFactory = Callable[[], SourceConnector]


class ConnectionWorker(QThread):
    """تست اتصال منبع بدون فریزکردن UI.

    سیگنال ``finished_result`` با (موفقیت، پیام، جزئیات) منتشر می‌شود.
    """

    finished_result = pyqtSignal(bool, str, dict)

    def __init__(self, source_factory: SourceFactory) -> None:
        super().__init__()
        self._factory = source_factory

    def run(self) -> None:  # noqa: D401 - اجرا در ترد جدا
        source: SourceConnector | None = None
        try:
            source = self._factory()
            result = source.test_connection()
            self.finished_result.emit(result.ok, result.message, dict(result.details))
        except ConnectorError as exc:
            self.finished_result.emit(False, exc.user_message, {"detail": exc.detail})
        except Exception as exc:  # noqa: BLE001 - هیچ استثنای خامی به UI نرسد
            self.finished_result.emit(False, "خطای پیش‌بینی‌نشده هنگام تست اتصال.", {"detail": str(exc)})
        finally:
            if source is not None:
                source.close()
