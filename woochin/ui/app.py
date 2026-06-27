"""راه‌اندازی QApplication و نقطهٔ ورود رابط کاربری."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QFontDatabase, QIcon
from PyQt6.QtWidgets import QApplication

from woochin.config import constants
from woochin.core.logging_config import setup_logging
from woochin.ui.context import AppContext
from woochin.ui.theme import ThemeManager
from woochin.ui.windows import MainWindow

_RESOURCES = Path(__file__).parent / "resources"
_FONTS_DIR = _RESOURCES / "fonts"
_FALLBACK_FONTS = ("Vazirmatn", "Vazir", "Tahoma", "Segoe UI", "Arial")


def load_app_font(app: QApplication) -> str:
    """بارگذاری فونت وزیر از منابع؛ در صورت نبود، سقوط به فونت سیستمی فارسی‌پسند."""
    family = ""
    if _FONTS_DIR.exists():
        for ttf in sorted(_FONTS_DIR.glob("*.ttf")):
            font_id = QFontDatabase.addApplicationFont(str(ttf))
            families = QFontDatabase.applicationFontFamilies(font_id)
            if families and not family:
                family = families[0]

    if not family:
        available = set(QFontDatabase.families())
        family = next((f for f in _FALLBACK_FONTS if f in available), "Tahoma")

    app.setFont(QFont(family, 10))
    return family


def build_application() -> tuple[QApplication, MainWindow, AppContext]:
    """ساخت برنامه و پنجرهٔ اصلی (بدون اجرای حلقهٔ رویداد) — برای تست هم مفید است."""
    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName(constants.APP_NAME)
    app.setApplicationDisplayName(constants.APP_DISPLAY_NAME)
    app.setStyle("Fusion")
    app.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

    icon_path = _RESOURCES / "app_icon.png"
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    family = load_app_font(app)

    context = AppContext.create()
    handler = context.log_bridge.make_handler(level=logging.INFO)
    setup_logging(level=logging.INFO, log_file=context.paths.log_file, extra_handlers=[handler])

    theme = ThemeManager(app, family, initial=context.settings.theme)
    window = MainWindow(context, theme)
    theme.apply(context.settings.theme)

    logging.getLogger("woochin").info("رابط کاربری راه‌اندازی شد (فونت: %s).", family)
    return app, window, context


def run() -> int:
    """اجرای کامل برنامه."""
    app, window, _context = build_application()
    window.show()
    window.show_welcome_if_needed()
    return app.exec()
