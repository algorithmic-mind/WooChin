"""تولید QSS و مدیریت تم زنده (روشن/تاریک)."""

from __future__ import annotations

from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtWidgets import QApplication

from .palette import PALETTES, Palette


def build_qss(p: Palette, font_family: str) -> str:
    """ساخت stylesheet کامل و یکدست برنامه."""
    return f"""
    * {{
        font-family: "{font_family}";
        font-size: 14px;
        outline: 0;
    }}
    /* پیش‌فرض: شفاف — فقط ریشه‌ها پس‌زمینه دارند تا در حالت تاریک هیچ مستطیل
       ناهماهنگی پشت متن/عناصر دیده نشود */
    QWidget {{ color: {p.text}; background: transparent; }}
    QMainWindow, QDialog {{ background-color: {p.bg}; }}
    #ContentArea {{ background-color: {p.bg}; }}
    QLabel, QCheckBox, QRadioButton {{ background: transparent; }}
    QToolTip {{
        background-color: {p.surface}; color: {p.text};
        border: 1px solid {p.border}; padding: 5px 9px; border-radius: 7px;
    }}

    /* ── تایپوگرافی ── */
    QLabel#H1 {{ font-size: 19px; font-weight: 800; color: {p.text}; }}
    QLabel#H2 {{ font-size: 16px; font-weight: 800; color: {p.text}; }}
    QLabel#H3 {{ font-size: 14px; font-weight: 800; color: {p.text}; }}
    QLabel#Muted {{ color: {p.text_muted}; font-size: 13px; }}
    QLabel#Faint {{ color: {p.text_faint}; font-size: 12px; }}
    QLabel#Badge {{
        background-color: {p.surface_sunken}; color: {p.text_muted};
        border-radius: 9px; padding: 3px 11px; font-size: 12px;
    }}
    QLabel#AccentBadge {{
        background-color: {p.accent_soft}; color: {p.accent};
        border-radius: 9px; padding: 3px 11px; font-size: 12px; font-weight: 700;
    }}

    /* ── نوار بالا ── */
    #Topbar {{ background-color: {p.topbar_bg}; border-bottom: 1px solid {p.border}; }}
    #TopbarTitle {{ font-size: 17px; font-weight: 800; color: {p.text}; }}
    #TopbarSubtitle {{ color: {p.text_muted}; font-size: 12px; }}

    /* ── کارت‌ها ── */
    QFrame#Card {{ background-color: {p.surface}; border: 1px solid {p.border}; border-radius: 14px; }}
    QFrame#SoftCard {{ background-color: {p.surface_sunken}; border: 1px solid {p.border}; border-radius: 12px; }}
    QFrame#Divider {{ background-color: {p.border}; max-height: 1px; min-height: 1px; border: none; }}

    /* ── سایدبار ── */
    #Sidebar {{ background-color: {p.sidebar_bg}; border-left: 1px solid {p.border}; }}
    #Logo {{ font-size: 19px; font-weight: 800; color: {p.accent}; }}
    #LogoSub {{ color: {p.text_faint}; font-size: 11px; }}
    #NavSection {{ color: {p.sidebar_muted}; font-size: 11px; font-weight: 700; padding: 0 8px; }}
    QPushButton#NavButton {{
        background-color: transparent; color: {p.sidebar_text};
        border: none; border-radius: 10px;
        padding: 10px 12px; text-align: right; font-size: 14px;
    }}
    QPushButton#NavButton:hover {{ background-color: {p.surface_hover}; }}
    QPushButton#NavButton:checked {{
        background-color: {p.sidebar_active_bg}; color: {p.sidebar_active_text};
        font-weight: 700;
    }}

    /* ── دکمه‌ها ── */
    QPushButton {{
        background-color: {p.surface}; color: {p.text};
        border: 1px solid {p.border_strong}; border-radius: 10px;
        padding: 8px 15px; font-size: 13px;
    }}
    QPushButton:hover {{ background-color: {p.surface_hover}; border-color: {p.text_faint}; }}
    QPushButton:disabled {{ color: {p.text_faint}; background-color: {p.surface_sunken}; border-color: {p.border}; }}
    QPushButton[variant="accent"] {{ background-color: {p.accent}; color: {p.accent_text}; border: none; font-weight: 700; }}
    QPushButton[variant="accent"]:hover {{ background-color: {p.accent_hover}; }}
    QPushButton[variant="accent"]:disabled {{ background-color: {p.surface_sunken}; color: {p.text_faint}; }}
    QPushButton[variant="danger"] {{ background-color: transparent; color: {p.danger}; border: 1px solid {p.danger}; }}
    QPushButton[variant="danger"]:hover {{ background-color: {p.danger}; color: #FFFFFF; }}
    QPushButton[variant="ghost"] {{ background-color: transparent; border: 1px solid transparent; color: {p.accent}; }}
    QPushButton[variant="ghost"]:hover {{ background-color: {p.accent_soft}; }}
    QPushButton[variant="icon"] {{ background-color: transparent; border: 1px solid transparent; padding: 7px; border-radius: 9px; }}
    QPushButton[variant="icon"]:hover {{ background-color: {p.surface_hover}; }}

    /* ── ورودی‌ها ── */
    QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QPlainTextEdit, QTextEdit, QTextBrowser {{
        background-color: {p.surface}; color: {p.text};
        border: 1px solid {p.border_strong}; border-radius: 10px;
        padding: 8px 11px; selection-background-color: {p.accent}; selection-color: {p.accent_text};
    }}
    QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus,
    QPlainTextEdit:focus, QTextEdit:focus {{ border: 1px solid {p.accent}; }}
    QLineEdit:disabled, QComboBox:disabled {{ background-color: {p.surface_sunken}; color: {p.text_faint}; }}
    QComboBox::drop-down {{ border: none; width: 22px; }}
    QComboBox QAbstractItemView {{
        background-color: {p.surface}; color: {p.text};
        border: 1px solid {p.border_strong}; border-radius: 8px; padding: 4px;
        selection-background-color: {p.accent_soft}; selection-color: {p.accent}; outline: 0;
    }}
    QSpinBox::up-button, QSpinBox::down-button,
    QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {{ width: 18px; border: none; background: transparent; }}

    /* ── جدول ── */
    QTableView, QTableWidget {{
        background-color: {p.surface}; alternate-background-color: {p.surface_hover};
        border: 1px solid {p.border}; border-radius: 12px; gridline-color: transparent;
        selection-background-color: {p.accent_soft}; selection-color: {p.text}; padding: 2px;
    }}
    QHeaderView::section {{
        background-color: {p.surface}; color: {p.text_muted};
        padding: 10px 8px; border: none; border-bottom: 1px solid {p.border}; font-weight: 700; font-size: 12px;
    }}
    QTableView::item {{ padding: 7px 6px; border-bottom: 1px solid {p.border}; }}
    QTableView::item:selected {{ background-color: {p.accent_soft}; color: {p.text}; }}
    QTableCornerButton::section {{ background-color: {p.surface}; border: none; }}

    /* ── نوار پیشرفت ── */
    QProgressBar {{
        background-color: {p.surface_sunken}; border: none; border-radius: 8px;
        height: 14px; text-align: center; color: {p.text_muted}; font-size: 11px;
    }}
    QProgressBar::chunk {{ background-color: {p.accent}; border-radius: 8px; }}

    /* ── چک‌باکس ── */
    QCheckBox, QRadioButton {{ spacing: 8px; color: {p.text}; }}
    QCheckBox::indicator, QRadioButton::indicator {{ width: 18px; height: 18px; }}
    QCheckBox::indicator {{ border: 1px solid {p.border_strong}; border-radius: 5px; background: {p.surface}; }}
    QCheckBox::indicator:hover {{ border-color: {p.accent}; }}
    QCheckBox::indicator:checked {{ background: {p.accent}; border-color: {p.accent}; }}

    /* ── تب‌ها ── */
    QTabWidget::pane {{ border: 1px solid {p.border}; border-radius: 12px; top: -1px; background: {p.surface}; }}
    QTabBar::tab {{ background: transparent; color: {p.text_muted}; padding: 9px 18px; border: none; }}
    QTabBar::tab:selected {{ color: {p.accent}; border-bottom: 2px solid {p.accent}; font-weight: 700; }}
    QTabBar::tab:hover {{ color: {p.text}; }}

    /* ── لیست ── */
    QListWidget {{ background-color: {p.surface}; border: 1px solid {p.border}; border-radius: 10px; padding: 4px; outline: 0; }}
    QListWidget::item {{ padding: 9px 10px; border-radius: 8px; color: {p.text}; }}
    QListWidget::item:hover {{ background-color: {p.surface_hover}; }}
    QListWidget::item:selected {{ background-color: {p.accent_soft}; color: {p.accent}; }}

    /* ── اسکرول‌بار ── */
    QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
    QScrollBar::handle:vertical {{ background: {p.border_strong}; border-radius: 5px; min-height: 30px; }}
    QScrollBar::handle:vertical:hover {{ background: {p.text_faint}; }}
    QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 2px; }}
    QScrollBar::handle:horizontal {{ background: {p.border_strong}; border-radius: 5px; min-width: 30px; }}
    QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; }}
    QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
    QScrollArea {{ border: none; background: transparent; }}

    QGroupBox {{ border: 1px solid {p.border}; border-radius: 12px; margin-top: 14px; padding: 16px; font-weight: 700; }}
    QGroupBox::title {{ subcontrol-origin: margin; right: 14px; padding: 0 6px; color: {p.text_muted}; }}

    /* ── Toast ── */
    #Toast {{ border-radius: 11px; padding: 12px 16px; border: 1px solid {p.border}; background: {p.surface}; }}
    #Toast[kind="success"] {{ background: {p.success_soft}; border: 1px solid {p.success}; }}
    #Toast[kind="error"] {{ background: {p.danger_soft}; border: 1px solid {p.danger}; }}
    #Toast[kind="info"] {{ background: {p.accent_soft}; border: 1px solid {p.accent}; }}
    #ToastText {{ font-weight: 700; font-size: 13px; background: transparent; }}

    /* ── Empty state ── */
    #EmptyTitle {{ font-size: 16px; font-weight: 800; color: {p.text}; }}
    #EmptyBody {{ color: {p.text_muted}; font-size: 13px; }}
    """


class ThemeManager(QObject):
    """اعمال و تعویض تم در زمان اجرا."""

    changed = pyqtSignal(str)

    def __init__(self, app: QApplication, font_family: str, initial: str = "light") -> None:
        super().__init__()
        self._app = app
        self._font_family = font_family
        self._current = initial if initial in PALETTES else "light"
        self._listeners: list = []

    @property
    def current(self) -> str:
        return self._current

    @property
    def palette(self) -> Palette:
        return PALETTES[self._current]

    def register(self, callback) -> None:
        """ثبت یک callback که با هر تغییر تم، پالت جدید را دریافت می‌کند.

        برای ویجت‌هایی که آیکن SVG رنگی دارند و باید با تم هماهنگ بمانند.
        فوراً یک‌بار با پالت فعلی فراخوانی می‌شود.
        """
        self._listeners.append(callback)
        callback(self.palette)

    def apply(self, name: str | None = None) -> None:
        if name is not None and name in PALETTES:
            self._current = name
        self._app.setStyleSheet(build_qss(self.palette, self._font_family))
        for callback in self._listeners:
            callback(self.palette)
        self.changed.emit(self._current)

    def toggle(self) -> None:
        self.apply("dark" if self._current == "light" else "light")
