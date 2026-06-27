"""کمک‌سازهای ساخت ویجت‌های پرتکرار (کارت، سرتیتر، دکمه، آیکن و …)."""

from __future__ import annotations

from PyQt6.QtCore import QSize, Qt
from PyQt6.QtWidgets import (
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from woochin.ui.theme.icons import make_icon


def form_layout(spacing: int = 12) -> QFormLayout:
    """QFormLayout با تنظیمات مناسب راست‌چین (برچسب‌ها تراز راست)."""
    form = QFormLayout()
    form.setSpacing(spacing)
    form.setLabelAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
    form.setFormAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
    form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
    form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.DontWrapRows)
    return form


def heading(text: str, object_name: str = "H1") -> QLabel:
    label = QLabel(text)
    label.setObjectName(object_name)
    return label


def muted_label(text: str = "") -> QLabel:
    label = QLabel(text)
    label.setObjectName("Muted")
    label.setWordWrap(True)
    return label


def faint_label(text: str = "") -> QLabel:
    label = QLabel(text)
    label.setObjectName("Faint")
    return label


def badge(text: str, *, accent: bool = False) -> QLabel:
    label = QLabel(text)
    label.setObjectName("AccentBadge" if accent else "Badge")
    return label


def _icon_color(palette, variant: str | None) -> str:
    if variant == "accent":
        return palette.accent_text
    if variant == "danger":
        return palette.danger
    if variant == "ghost":
        return palette.accent
    return palette.text_muted


def make_button(text: str, variant: str | None = None) -> QPushButton:
    button = QPushButton(text)
    if variant:
        button.setProperty("variant", variant)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    return button


def icon_button(
    text: str,
    icon_name: str,
    theme,
    *,
    variant: str | None = None,
    icon_size: int = 16,
) -> QPushButton:
    """دکمهٔ آیکن‌دار که رنگ آیکنش با تم هماهنگ می‌ماند."""
    button = make_button(text, variant)
    button.setIconSize(QSize(icon_size, icon_size))

    def refresh(palette) -> None:
        button.setIcon(make_icon(icon_name, _icon_color(palette, variant), icon_size))

    if theme is not None:
        theme.register(refresh)
    return button


def static_icon_button(
    text: str,
    icon_name: str,
    palette,
    *,
    variant: str | None = None,
    icon_size: int = 16,
) -> QPushButton:
    """دکمهٔ آیکن‌دار با رنگ ثابت (بدون ثبت‌نام در تم).

    مناسب دکمه‌های موقتِ ردیف‌های جدول که با هر بازخوانی دوباره ساخته می‌شوند.
    """
    button = make_button(text, variant)
    button.setIconSize(QSize(icon_size, icon_size))
    button.setIcon(make_icon(icon_name, _icon_color(palette, variant), icon_size))
    return button


def icon_only_button(icon_name: str, theme, *, tooltip: str = "", icon_size: int = 18) -> QPushButton:
    button = QPushButton()
    button.setProperty("variant", "icon")
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    button.setIconSize(QSize(icon_size, icon_size))
    if tooltip:
        button.setToolTip(tooltip)

    def refresh(palette) -> None:
        button.setIcon(make_icon(icon_name, palette.text_muted, icon_size))

    if theme is not None:
        theme.register(refresh)
    return button


def card(margins: tuple[int, int, int, int] = (20, 18, 20, 18), spacing: int = 12) -> tuple[QFrame, QVBoxLayout]:
    frame = QFrame()
    frame.setObjectName("Card")
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(*margins)
    layout.setSpacing(spacing)
    return frame, layout


def soft_card(margins: tuple[int, int, int, int] = (16, 14, 16, 14), spacing: int = 10) -> tuple[QFrame, QVBoxLayout]:
    frame = QFrame()
    frame.setObjectName("SoftCard")
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(*margins)
    layout.setSpacing(spacing)
    return frame, layout


def h_divider() -> QFrame:
    line = QFrame()
    line.setObjectName("Divider")
    line.setFrameShape(QFrame.Shape.HLine)
    return line


def right_aligned_row(widget: QWidget) -> QWidget:
    """قراردادن یک ویجت چسبیده به راست از طریق چیدمان (نه text-align).

    در RTL، ``setAlignment(AlignRight)`` روی متن فارسی برعکس می‌شود؛ این روش
    لیبل را با اندازهٔ محتوا سمت راست می‌نشاند و مستقل از مشکل تراز متن است.
    """
    box = QWidget()
    layout = QHBoxLayout(box)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(0)
    layout.addWidget(widget)  # اولین ویجت در RTL → سمت راست
    layout.addStretch(1)
    return box


def h_row(spacing: int = 8) -> tuple[QWidget, QHBoxLayout]:
    widget = QWidget()
    layout = QHBoxLayout(widget)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(spacing)
    # بدون setDirection: در برنامهٔ RTL، اولین ویجتِ افزوده‌شده سمت راست می‌نشیند.
    return widget, layout
