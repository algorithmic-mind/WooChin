"""نوار بالای محتوا: عنوان صفحهٔ جاری + کلید تعویض تم."""

from __future__ import annotations

from PyQt6.QtCore import QSize, Qt, pyqtSignal
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from woochin.ui.theme.icons import make_icon
from woochin.ui.widgets.common import right_aligned_row


class Topbar(QFrame):
    toggle_theme = pyqtSignal()
    open_settings = pyqtSignal()
    open_wizard = pyqtSignal()

    def __init__(self, theme) -> None:
        super().__init__()
        self._theme = theme
        self.setObjectName("Topbar")
        self.setFixedHeight(68)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(26, 0, 18, 0)
        layout.setSpacing(12)
        # بدون setDirection: در RTL، اولین ویجت (عنوان) سمت راست می‌نشیند.

        title_area = QWidget()
        title_layout = QVBoxLayout(title_area)
        title_layout.setContentsMargins(0, 0, 0, 0)
        title_layout.setSpacing(1)
        self._title = QLabel("")
        self._title.setObjectName("TopbarTitle")
        self._subtitle = QLabel("")
        self._subtitle.setObjectName("TopbarSubtitle")
        title_layout.addWidget(right_aligned_row(self._title))
        title_layout.addWidget(right_aligned_row(self._subtitle))

        layout.addWidget(title_area)
        layout.addStretch(1)

        self._wizard_btn = QPushButton("حالت ساده")
        self._wizard_btn.setProperty("variant", "accent")
        self._wizard_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._wizard_btn.setIconSize(QSize(16, 16))
        self._wizard_btn.clicked.connect(self.open_wizard.emit)
        layout.addWidget(self._wizard_btn)

        self._settings_btn = QPushButton()
        self._settings_btn.setProperty("variant", "icon")
        self._settings_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._settings_btn.setIconSize(QSize(19, 19))
        self._settings_btn.setToolTip("تنظیمات هوش مصنوعی")
        self._settings_btn.clicked.connect(self.open_settings.emit)
        layout.addWidget(self._settings_btn)

        self._theme_btn = QPushButton()
        self._theme_btn.setProperty("variant", "icon")
        self._theme_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._theme_btn.setIconSize(QSize(19, 19))
        self._theme_btn.clicked.connect(self.toggle_theme.emit)
        layout.addWidget(self._theme_btn)

        theme.register(self._refresh)

    def set_page(self, title: str, subtitle: str = "") -> None:
        self._title.setText(title)
        self._subtitle.setText(subtitle)
        self._subtitle.setVisible(bool(subtitle))

    def _refresh(self, palette) -> None:
        icon = "sun" if palette.is_dark else "moon"
        self._theme_btn.setIcon(make_icon(icon, palette.text_muted, 19))
        self._theme_btn.setToolTip("تم روشن" if palette.is_dark else "تم تاریک")
        self._wizard_btn.setIcon(make_icon("play", palette.accent_text, 16))
        self._settings_btn.setIcon(make_icon("settings", palette.text_muted, 19))
