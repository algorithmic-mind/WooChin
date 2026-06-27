"""پل بین ماژول ``logging`` هسته و پنل لاگ Qt.

یک ``logging.Handler`` که هر رکورد را به‌صورت سیگنال Qt منتشر می‌کند. چون
emit ممکن است از داخل worker thread فراخوانی شود، اتصال سیگنال‌ها به‌صورت
queued (پیش‌فرض بین‌تردی Qt) امن است.
"""

from __future__ import annotations

import logging

from PyQt6.QtCore import QObject, pyqtSignal


class QtLogBridge(QObject):
    """ناقل رکوردهای لاگ به رابط کاربری."""

    record = pyqtSignal(str, str, str)  # (سطح، نام لاگر، پیام قالب‌بندی‌شده)

    def make_handler(self, level: int = logging.INFO) -> logging.Handler:
        bridge = self

        class _BridgeHandler(logging.Handler):
            def emit(self, record: logging.LogRecord) -> None:
                try:
                    message = self.format(record)
                    bridge.record.emit(record.levelname, record.name, message)
                except Exception:  # noqa: BLE001 - لاگ هرگز نباید برنامه را بشکند
                    self.handleError(record)

        handler = _BridgeHandler()
        handler.setLevel(level)
        return handler
