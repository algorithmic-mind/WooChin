"""پنجرهٔ اصلی: سایدبار + نوار بالا + ناحیهٔ صفحات."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QMainWindow,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from woochin.config import constants
from woochin.ui.context import AppContext
from woochin.ui.pages import (
    ConnectionsPage,
    ExtractPage,
    HelpPage,
    ImportPage,
    LogsPage,
    MappingPage,
    ProductsPage,
    ProjectsPage,
)
from woochin.ui.theme import ThemeManager
from woochin.ui.widgets.sidebar import Sidebar
from woochin.ui.widgets.toast import ToastManager
from woochin.ui.widgets.topbar import Topbar

# کلید → (عنوان، زیرعنوان) برای نوار بالا
PAGE_META: dict[str, tuple[str, str]] = {
    "projects": ("پروژه‌ها", "هر استخراج یا ایمپورت یک پروژهٔ مستقل است"),
    "connections": ("اتصال‌ها", "اعتبارنامهٔ مبدأ و مقصد را بسازید و آزمایش کنید"),
    "extract": ("استخراج", "از یک اتصال منبع، محصولات را استخراج و کش کنید"),
    "products": ("محصولات", "محصولات کش‌شده را ببینید و برای مراحل بعد انتخاب کنید"),
    "mapping": ("نگاشت", "نگاشت دسته و ویژگی و قوانین تبدیل به مقصد"),
    "import": ("ایمپورت", "درج معکوس محصولات در سایت مقصد"),
    "logs": ("لاگ‌ها", "رویدادهای زندهٔ برنامه و عملیات"),
    "help": ("راهنما", "دریافت کلید API ووکامرس و Application Password وردپرس"),
}


class MainWindow(QMainWindow):
    def __init__(self, context: AppContext, theme: ThemeManager) -> None:
        super().__init__()
        self.ctx = context
        self.theme = theme
        self.ctx.theme = theme
        self.ctx.toast = ToastManager(self, theme)

        self.setWindowTitle(f"{constants.APP_DISPLAY_NAME} — مهاجرت محصولات ووکامرس")
        self.setMinimumSize(1120, 720)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

        central = QWidget()
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        # توجه: setDirection نمی‌گذاریم؛ در برنامهٔ RTL، چیدمان پیش‌فرض اولین ویجت
        # (سایدبار) را سمت راست می‌برد. setDirection(RTL) باعث دوبار برعکس‌شدن می‌شود.

        # سایدبار (اولین ویجت → سمت راست)
        self._sidebar = Sidebar(theme)
        self._sidebar.navigate.connect(self.switch)
        root.addWidget(self._sidebar)

        # ستون چپ: نوار بالا + صفحات
        left = QWidget()
        left.setObjectName("ContentArea")
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(0)

        self._topbar = Topbar(theme)
        self._topbar.toggle_theme.connect(self.theme.toggle)
        self._topbar.open_wizard.connect(self.open_wizard)
        self._topbar.open_settings.connect(self.open_ai_settings)
        left_layout.addWidget(self._topbar)

        self._stack = QStackedWidget()
        left_layout.addWidget(self._stack, 1)
        root.addWidget(left, 1)

        self.setCentralWidget(central)

        self._pages: dict[str, QWidget] = {}
        self._build_pages()

        self.theme.changed.connect(self._on_theme_changed)
        self.switch("projects")

    def _build_pages(self) -> None:
        projects = ProjectsPage(self.ctx)
        projects.open_products.connect(self._open_products)
        projects.navigate_to.connect(self.switch)

        extract = ExtractPage(self.ctx)
        extract.open_products.connect(self._open_products)
        extract.navigate_to.connect(self.switch)

        products = ProductsPage(self.ctx)
        products.navigate_to.connect(self.switch)
        self._products_page = products

        mapping = MappingPage(self.ctx)
        mapping.navigate_to.connect(self.switch)

        import_page = ImportPage(self.ctx)
        import_page.navigate_to.connect(self.switch)

        pages = {
            "projects": projects,
            "connections": ConnectionsPage(self.ctx),
            "extract": extract,
            "products": products,
            "mapping": mapping,
            "import": import_page,
            "logs": LogsPage(self.ctx),
            "help": HelpPage(self.ctx),
        }
        for key, page in pages.items():
            self._pages[key] = page
            self._stack.addWidget(page)

    # ── ناوبری ──────────────────────────────────────────────────
    def switch(self, key: str) -> None:
        if key not in self._pages:
            return
        page = self._pages[key]
        self._stack.setCurrentWidget(page)
        self._sidebar.set_active(key)
        title, subtitle = PAGE_META.get(key, (key, ""))
        self._topbar.set_page(title, subtitle)
        on_show = getattr(page, "on_show", None)
        if callable(on_show):
            on_show()

    def _open_products(self, project_id: int) -> None:
        self._stack.setCurrentWidget(self._products_page)
        self._sidebar.set_active("products")
        title, subtitle = PAGE_META["products"]
        self._topbar.set_page(title, subtitle)
        self._products_page.load_project(project_id)

    def _on_theme_changed(self, name: str) -> None:
        self.ctx.settings.theme = name
        self.ctx.save_settings()

    # ── حالت ساده (ویزارد) ──────────────────────────────────────
    def open_wizard(self) -> None:
        from woochin.ui.windows.wizard import WizardDialog

        WizardDialog(self.ctx, self).exec()
        self.switch("projects")

    def open_ai_settings(self) -> None:
        from woochin.ui.windows.ai_settings import AISettingsDialog

        AISettingsDialog(self.ctx, self).exec()

    def show_welcome_if_needed(self) -> None:
        if not self.ctx.settings.show_welcome:
            return
        from woochin.ui.windows.wizard import WelcomeDialog

        dialog = WelcomeDialog(self)
        dialog.exec()
        if dialog.dont_show:
            self.ctx.settings.show_welcome = False
            self.ctx.save_settings()
        if dialog.start_simple:
            self.open_wizard()
