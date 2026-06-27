"""کلاس پایهٔ صفحات + اسکلت چیدمان یکدست."""

from __future__ import annotations

from PyQt6.QtWidgets import (
    QFrame,
    QLabel,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from woochin.ui.context import AppContext
from woochin.ui.widgets.common import card, heading, muted_label


class BasePage(QWidget):
    """پایهٔ همهٔ صفحات؛ ارجاع به زمینهٔ برنامه را نگه می‌دارد."""

    def __init__(self, context: AppContext) -> None:
        super().__init__()
        self.ctx = context

    def on_show(self) -> None:
        """هنگام نمایش صفحه فراخوانی می‌شود (برای تازه‌سازی داده)."""

    def toast(self, message: str, kind: str = "info") -> None:
        """نمایش اعلان شناور (اگر میزبان آن را فراهم کرده باشد)."""
        manager = getattr(self.ctx, "toast", None)
        if manager is not None:
            manager.show(message, kind=kind)


def scroll_body(page: QWidget, *, spacing: int = 16, margins=(26, 22, 26, 24)) -> QVBoxLayout:
    """بدنهٔ اسکرول‌شوندهٔ صفحه (برای صفحات فرمی)."""
    outer = QVBoxLayout(page)
    outer.setContentsMargins(0, 0, 0, 0)
    outer.setSpacing(0)

    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setFrameShape(QFrame.Shape.NoFrame)

    content = QWidget()
    content.setObjectName("ContentArea")
    layout = QVBoxLayout(content)
    layout.setContentsMargins(*margins)
    layout.setSpacing(spacing)

    scroll.setWidget(content)
    outer.addWidget(scroll)
    return layout


def fixed_body(page: QWidget, *, spacing: int = 14, margins=(26, 22, 26, 22)) -> QVBoxLayout:
    """بدنهٔ ثابت صفحه (برای صفحات جدول‌محور که خودشان فضا را پر می‌کنند)."""
    layout = QVBoxLayout(page)
    layout.setContentsMargins(*margins)
    layout.setSpacing(spacing)
    return layout


def build_coming_soon(badge_text: str, description: str, features: list[str]) -> QWidget:
    """کارت «به‌زودی» برای فازهای آینده."""
    frame, layout = card(margins=(24, 22, 24, 22), spacing=12)
    chip = QLabel(badge_text)
    chip.setObjectName("AccentBadge")
    layout.addWidget(chip)
    layout.addWidget(heading(description, "H2"))
    layout.addSpacing(4)
    for feature in features:
        row = muted_label(f"•   {feature}")
        layout.addWidget(row)
    return frame
