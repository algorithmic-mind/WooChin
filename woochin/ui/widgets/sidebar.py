"""سایدبار ناوبری راست‌چین، بخش‌بندی‌شده و با آیکن‌های هماهنگ با تم.

برای جلوگیری از مشکلات تراز در RTL، هر آیتم با چیدمان داخلی **صریح** ساخته می‌شود
(آیکن و متن در سمت راست) و به جهت ارثی برنامه وابسته نیست.
"""

from __future__ import annotations

from PyQt6.QtCore import QSize, Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
)

from woochin.ui.theme.icons import make_icon
from woochin.ui.widgets.common import right_aligned_row

SECTIONS: list[tuple[str, list[tuple[str, str, str]]]] = [
    (
        "جریان کار",
        [
            ("connections", "اتصال‌ها", "connections"),
            ("extract", "استخراج", "extract"),
            ("products", "محصولات", "products"),
            ("mapping", "نگاشت", "mapping"),
            ("import", "ایمپورت", "import"),
        ],
    ),
    (
        "مدیریت",
        [
            ("projects", "پروژه‌ها", "projects"),
            ("logs", "لاگ‌ها", "logs"),
            ("help", "راهنما", "help"),
        ],
    ),
]


class NavButton(QPushButton):
    """دکمهٔ ناوبری با چیدمان داخلی صریح (متن و آیکن چسبیده به راست)."""

    def __init__(self, label: str, icon_name: str) -> None:
        super().__init__()
        self.setObjectName("NavButton")
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(42)
        self.icon_name = icon_name

        row = QHBoxLayout(self)
        row.setContentsMargins(14, 0, 14, 0)
        row.setSpacing(10)
        # بدون setDirection. در RTL: اولین ویجت (آیکن) سمت راست، سپس متن، و stretch
        # در انتها فضای سمت چپ را پر می‌کند → آیکن و متن چسبیده به راست.
        self._icon = QLabel()
        self._icon.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._icon.setFixedSize(20, 20)
        self._icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._text = QLabel(label)
        self._text.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        row.addWidget(self._icon)
        row.addWidget(self._text)
        row.addStretch(1)

    def apply(self, palette, active: bool) -> None:
        color = palette.sidebar_active_text if active else palette.sidebar_text
        self._icon.setPixmap(make_icon(self.icon_name, color, 18).pixmap(QSize(18, 18)))
        weight = "700" if active else "500"
        self._text.setStyleSheet(f"color:{color}; font-weight:{weight}; background:transparent;")


class Sidebar(QFrame):
    """ستون ناوبری با دکمه‌های انحصاری و آیکن SVG."""

    navigate = pyqtSignal(str)

    def __init__(self, theme) -> None:
        super().__init__()
        self._theme = theme
        self._buttons: dict[str, NavButton] = {}
        self._active: str | None = None

        self.setObjectName("Sidebar")
        self.setFixedWidth(228)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 20, 14, 16)
        layout.setSpacing(4)

        logo = QLabel("ووچین")
        logo.setObjectName("Logo")
        layout.addWidget(right_aligned_row(logo))
        sub = QLabel("مهاجرت محصولات ووکامرس")
        sub.setObjectName("LogoSub")
        layout.addWidget(right_aligned_row(sub))
        layout.addSpacing(16)

        self._group = QButtonGroup(self)
        self._group.setExclusive(True)

        for title, items in SECTIONS:
            section = QLabel(title)
            section.setObjectName("NavSection")
            layout.addWidget(right_aligned_row(section))
            layout.addSpacing(2)
            for key, label, icon in items:
                button = NavButton(label, icon)
                button.clicked.connect(lambda _checked, k=key: self.navigate.emit(k))
                self._group.addButton(button)
                self._buttons[key] = button
                layout.addWidget(button)
            layout.addSpacing(14)

        layout.addStretch(1)

        version = QLabel("نسخهٔ ۰٫۱٫۰")
        version.setObjectName("Faint")
        layout.addWidget(right_aligned_row(version))

        dev = QLabel("توسعه‌دهنده: امیرحسین خسروی")
        dev.setObjectName("Faint")
        layout.addWidget(right_aligned_row(dev))

        site = QLabel('<a href="https://amirkho.ir" style="color:#8B7AE0;">amirkho.ir</a>')
        site.setObjectName("Faint")
        site.setOpenExternalLinks(True)
        layout.addWidget(right_aligned_row(site))

        self._theme.register(self.apply_palette)

    def set_active(self, key: str) -> None:
        if key not in self._buttons:
            return
        self._active = key
        for k, button in self._buttons.items():
            button.setChecked(k == key)
        self.apply_palette(self._theme.palette)

    def apply_palette(self, palette) -> None:
        for key, button in self._buttons.items():
            button.apply(palette, key == self._active)
