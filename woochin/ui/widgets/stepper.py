"""نشانگر مرحله‌ای دایره‌ای شماره‌دار (مثل فرم‌های ثبت‌نام چندمرحله‌ای).

دایره‌ها با شماره، خطوط رابط و برچسب زیر هر دایره؛ راست‌چین (مرحلهٔ ۱ سمت راست).
"""

from __future__ import annotations

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QBrush, QColor, QFont, QPainter, QPen
from PyQt6.QtWidgets import QWidget

_FA_DIGITS = {str(i): d for i, d in enumerate("۰۱۲۳۴۵۶۷۸۹")}


def _fa(num: int) -> str:
    return "".join(_FA_DIGITS.get(ch, ch) for ch in str(num))


class Stepper(QWidget):
    """نمایش پیشرفت مرحله‌ای به‌صورت دایره‌های شماره‌دار."""

    def __init__(self, theme) -> None:
        super().__init__()
        self._steps: list[str] = []
        self._current = 0
        self._palette = theme.palette
        self.setMinimumHeight(74)
        theme.register(self._on_palette)

    def set_steps(self, labels: list[str]) -> None:
        self._steps = labels
        self.update()

    def set_current(self, index: int) -> None:
        self._current = index
        self.update()

    def _on_palette(self, palette) -> None:
        self._palette = palette
        self.update()

    def paintEvent(self, _event) -> None:
        if not self._steps:
            return
        p = self._palette
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        n = len(self._steps)
        radius = 15
        padding = 36
        cy = 22
        width = self.width()
        usable = max(1, width - 2 * padding)
        gap = usable / (n - 1) if n > 1 else 0
        # راست‌چین: مرحلهٔ ۰ سمت راست
        centers = [width - padding - i * gap for i in range(n)]

        accent = QColor(p.accent)
        border = QColor(p.border_strong)
        surface = QColor(p.surface)

        # خطوط رابط
        for i in range(n - 1):
            done = i < self._current
            pen = QPen(accent if done else border, 2)
            painter.setPen(pen)
            painter.drawLine(int(centers[i]) - radius, cy, int(centers[i + 1]) + radius, cy)

        font = QFont(self.font())
        font.setPointSize(11)
        font.setBold(True)

        label_font = QFont(self.font())
        label_font.setPointSize(10)

        for i, label in enumerate(self._steps):
            cx = int(centers[i])
            completed = i < self._current
            active = i == self._current

            if completed or active:
                painter.setBrush(QBrush(accent))
                painter.setPen(QPen(accent, 2))
            else:
                painter.setBrush(QBrush(surface))
                painter.setPen(QPen(border, 2))
            painter.drawEllipse(QRectF(cx - radius, cy - radius, 2 * radius, 2 * radius))

            # شمارهٔ داخل دایره
            painter.setFont(font)
            if completed or active:
                painter.setPen(QPen(QColor(p.accent_text)))
            else:
                painter.setPen(QPen(QColor(p.text_muted)))
            painter.drawText(
                QRectF(cx - radius, cy - radius, 2 * radius, 2 * radius),
                Qt.AlignmentFlag.AlignCenter,
                _fa(i + 1),
            )

            # برچسب زیر دایره
            painter.setFont(label_font)
            painter.setPen(QPen(QColor(p.text if (active or completed) else p.text_muted)))
            painter.drawText(
                QRectF(cx - 55, cy + radius + 6, 110, 18),
                Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop,
                label,
            )

        painter.end()
