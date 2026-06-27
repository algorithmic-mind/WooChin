"""اعلان شناور (Toast) برای بازخورد غیرمزاحم."""

from __future__ import annotations

from PyQt6.QtCore import QSize, Qt, QTimer
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QWidget

from woochin.ui.theme.icons import make_icon

_KIND_ICON = {"success": "check", "error": "trash", "info": "help"}


class ToastManager:
    """مدیریت یک اعلان شناور در پایینِ پنجرهٔ میزبان."""

    def __init__(self, host: QWidget, theme) -> None:
        self._host = host
        self._theme = theme

        self._toast = QFrame(host)
        self._toast.setObjectName("Toast")
        self._toast.setVisible(False)
        layout = QHBoxLayout(self._toast)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(10)

        self._icon = QLabel()
        self._text = QLabel()
        self._text.setObjectName("ToastText")
        layout.addWidget(self._icon)
        layout.addWidget(self._text)

        self._timer = QTimer(host)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._toast.hide)

    def show(self, message: str, *, kind: str = "info", msecs: int = 3200) -> None:
        palette = self._theme.palette if self._theme else None
        self._toast.setProperty("kind", kind)
        self._toast.style().unpolish(self._toast)
        self._toast.style().polish(self._toast)

        self._text.setText(message)
        if palette is not None:
            color = {"success": palette.success, "error": palette.danger}.get(kind, palette.accent)
            self._icon.setPixmap(make_icon(_KIND_ICON.get(kind, "help"), color, 18).pixmap(QSize(18, 18)))

        self._toast.adjustSize()
        self._reposition()
        self._toast.setVisible(True)
        self._toast.raise_()
        self._timer.start(msecs)

    def _reposition(self) -> None:
        host = self._host
        toast = self._toast
        x = (host.width() - toast.width()) // 2
        y = host.height() - toast.height() - 28
        toast.move(max(12, x), max(12, y))
