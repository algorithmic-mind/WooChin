"""تست دود رابط کاربری (بدون نمایشگر، با پلتفرم offscreen).

ساخت پنجرهٔ اصلی، پیمایش همهٔ صفحات و تعویض تم را بررسی می‌کند تا از سالم‌بودن
سیم‌کشی سیگنال/اسلات و QSS مطمئن شویم.
"""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

pytest.importorskip("PyQt6")

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication, QLabel

from woochin.config.settings import AppPaths, Settings
from woochin.core.connectors.source import normalize_api_product
from woochin.core.security import CredentialVault
from woochin.core.storage import Database, ProductRepository, ProjectKind, ProjectRepository
from woochin.samples import sample_raw_products
from woochin.ui.context import AppContext
from woochin.ui.logging_bridge import QtLogBridge
from woochin.ui.theme import ThemeManager
from woochin.ui.windows import MainWindow

NAV_KEYS = ["projects", "connections", "extract", "products", "mapping", "import", "logs", "help"]


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    app.setStyle("Fusion")
    app.setLayoutDirection(Qt.LayoutDirection.RightToLeft)  # مطابق برنامهٔ واقعی
    yield app


@pytest.fixture
def context(tmp_path, qapp):
    paths = AppPaths.create(tmp_path)
    ctx = AppContext(
        paths=paths,
        settings=Settings(),
        database=Database.in_memory(),
        vault=CredentialVault(paths=paths),
        log_bridge=QtLogBridge(),
    )
    ctx.theme = ThemeManager(qapp, "Tahoma", initial="light")
    return ctx


def test_main_window_builds_all_pages(qapp, context):
    theme = ThemeManager(qapp, "Tahoma", initial="light")
    window = MainWindow(context, theme)
    theme.apply("light")

    assert window._stack.count() == len(NAV_KEYS)
    for key in NAV_KEYS:
        window.switch(key)
        qapp.processEvents()


def test_theme_toggle_switches_palette(qapp, context):
    theme = ThemeManager(qapp, "Tahoma", initial="light")
    MainWindow(context, theme)
    assert theme.current == "light"
    theme.toggle()
    assert theme.current == "dark"
    theme.toggle()
    assert theme.current == "light"


def test_products_page_shows_extracted_rows(qapp, context):
    products = [normalize_api_product(raw, var) for raw, var in sample_raw_products()]
    with context.database.session() as session:
        project_id = ProjectRepository(session).create("نمونه", kind=ProjectKind.EXTRACTION).id
        ProductRepository(session).upsert_many(project_id, products)

    theme = ThemeManager(qapp, "Tahoma", initial="light")
    window = MainWindow(context, theme)
    window._open_products(project_id)
    qapp.processEvents()

    inner_table = window._products_page._table._table
    assert inner_table.rowCount() == 3


def test_rtl_sidebar_and_topbar_on_the_right(qapp, context):
    """محافظ رگرسیون: در RTL، سایدبار و عنوان نوار بالا باید سمت راست باشند."""
    theme = ThemeManager(qapp, "Tahoma", initial="light")
    window = MainWindow(context, theme)
    window.resize(1000, 700)
    window.show()
    qapp.processEvents()
    window.switch("projects")
    qapp.processEvents()

    half = window.width() / 2
    sidebar = window._sidebar
    sidebar_x = sidebar.mapTo(window, sidebar.rect().topLeft()).x()
    assert sidebar_x > half, "سایدبار باید سمت راست باشد"

    button = sidebar._buttons["projects"]
    icon_x = button._icon.mapTo(window, button._icon.rect().center()).x()
    text_x = button._text.mapTo(window, button._text.rect().center()).x()
    assert icon_x > text_x, "آیکن ناوبری باید راستِ متن باشد"
    assert text_x > half, "متن ناوبری باید سمت راست باشد"

    # لوگو، شعار و عناوین صفحه هم باید سمت راست باشند (متن فارسی + AlignRight برعکس می‌شود)
    logo = next(lbl for lbl in sidebar.findChildren(QLabel) if lbl.text() == "ووچین")
    assert logo.mapTo(window, logo.rect().center()).x() > half, "لوگو باید سمت راست باشد"

    title = window._topbar._title
    assert title.mapTo(window, title.rect().center()).x() > half, "عنوان نوار بالا باید سمت راست باشد"

    window.close()


def test_product_detail_dialog_builds(qapp, context):
    from woochin.ui.windows.product_detail import ProductDetailDialog

    products = [normalize_api_product(raw, var) for raw, var in sample_raw_products()]
    variable = next(p for p in products if p.variations)
    assert variable.categories and variable.attributes  # نمونه دسته و ویژگی دارد
    dialog = ProductDetailDialog(variable)
    qapp.processEvents()
    assert dialog.windowTitle()


def test_ai_settings_dialog_builds(qapp, context):
    from woochin.ui.windows.ai_settings import AISettingsDialog

    dialog = AISettingsDialog(context)
    qapp.processEvents()
    assert dialog.windowTitle()


def test_product_editor_saves_name_edit(qapp, context):
    from woochin.core.storage import ProductRepository, ProjectRepository, row_to_product
    from woochin.ui.windows.product_detail import ProductDetailDialog

    products = [normalize_api_product(raw, var) for raw, var in sample_raw_products()]
    with context.database.session() as session:
        pid = ProjectRepository(session).create("p").id
        ProductRepository(session).upsert_many(pid, products[:1])
        item_id = ProductRepository(session).list_rows(pid)[0].id
        product = row_to_product(ProductRepository(session).get(item_id))

    dialog = ProductDetailDialog(product, item_id, context)
    dialog._name_edit.setText("نام ویرایش‌شده")
    dialog._full_edit.setPlainText("توضیح جدید")
    dialog._on_save()
    qapp.processEvents()

    with context.database.session() as session:
        row = ProductRepository(session).get(item_id)
        assert row.name == "نام ویرایش‌شده"
        assert row_to_product(row).description == "توضیح جدید"


def test_wizard_and_welcome_build(qapp, context):
    from woochin.ui.windows.wizard import WelcomeDialog, WizardDialog

    WelcomeDialog()
    wizard = WizardDialog(context)
    assert wizard._stack.count() == 4


def test_log_bridge_reaches_logs_page(qapp, context):
    import logging

    theme = ThemeManager(qapp, "Tahoma", initial="light")
    window = MainWindow(context, theme)
    window.switch("logs")

    handler = context.log_bridge.make_handler()
    logger = logging.getLogger("woochin.test")
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.warning("پیام آزمایشی")
    qapp.processEvents()

    logs_page = window._pages["logs"]
    assert any("پیام آزمایشی" in entry[2] for entry in logs_page._entries)
