"""صفحهٔ محصولات: نمایش محصولات کش‌شدهٔ یک پروژه با انتخاب چندتایی."""

from __future__ import annotations

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QComboBox, QStackedWidget

from woochin.core.storage import ProductRepository, ProjectRepository, row_to_product
from woochin.ui.widgets.common import h_row, icon_button, muted_label
from woochin.ui.widgets.empty_state import EmptyState
from woochin.ui.widgets.product_table import ProductRow, ProductTable

from .base_page import BasePage, fixed_body


class ProductsPage(BasePage):
    navigate_to = pyqtSignal(str)

    def __init__(self, context) -> None:
        super().__init__(context)
        self._project_ids: list[int] = []

        body = fixed_body(self)

        toolbar, tb_layout = h_row(8)
        tb_layout.addWidget(muted_label("پروژه:"))
        self._combo = QComboBox()
        self._combo.setMinimumWidth(260)
        self._combo.currentIndexChanged.connect(self._on_project_changed)
        tb_layout.addWidget(self._combo)
        btn_refresh = icon_button("تازه‌سازی", "refresh", self.ctx.theme)
        btn_refresh.clicked.connect(self.on_show)
        tb_layout.addWidget(btn_refresh)
        tb_layout.addWidget(muted_label("(دوبار کلیک = جزئیات کامل)"))
        tb_layout.addStretch(1)
        self._selection_label = muted_label("")
        tb_layout.addWidget(self._selection_label)
        self._btn_next = icon_button("ادامه به نگاشت", "mapping", self.ctx.theme, variant="accent")
        self._btn_next.clicked.connect(lambda: self.navigate_to.emit("mapping"))
        tb_layout.addWidget(self._btn_next)
        body.addWidget(toolbar)

        # سوییچ بین جدول و وضعیت خالی
        self._stack = QStackedWidget()
        self._table = ProductTable()
        self._table.selection_changed.connect(self._on_selection_changed)
        self._table.row_double_clicked.connect(self._show_detail)
        self._stack.addWidget(self._table)

        self._empty = EmptyState(
            "products",
            "محصولی برای نمایش نیست",
            "هنوز هیچ استخراجی انجام نشده است. از صفحهٔ «استخراج» اولین محصولات را دریافت کنید.",
            action_text="رفتن به استخراج",
            theme=self.ctx.theme,
        )
        self._empty.action_clicked.connect(lambda: self.navigate_to.emit("extract"))
        self._stack.addWidget(self._empty)
        body.addWidget(self._stack, 1)

    def on_show(self) -> None:
        current = self._current_project_id()
        self._reload_projects()
        target = current if current in self._project_ids else (self._project_ids[0] if self._project_ids else None)
        if target is not None:
            self.load_project(target)
        else:
            self._table.load_rows([])
            self._stack.setCurrentWidget(self._empty)

    def load_project(self, project_id: int) -> None:
        self._reload_projects()
        if project_id in self._project_ids:
            self._combo.blockSignals(True)
            self._combo.setCurrentIndex(self._project_ids.index(project_id))
            self._combo.blockSignals(False)
        self._load_rows(project_id)

    # ── داخلی ───────────────────────────────────────────────────
    def _reload_projects(self) -> None:
        selected = self._current_project_id()
        self._combo.blockSignals(True)
        self._combo.clear()
        self._project_ids = []
        with self.ctx.database.session() as session:
            for project in ProjectRepository(session).list():
                self._combo.addItem(f"{project.name}  (#{project.id})", project.id)
                self._project_ids.append(project.id)
        if selected in self._project_ids:
            self._combo.setCurrentIndex(self._project_ids.index(selected))
        self._combo.blockSignals(False)

    def _current_project_id(self) -> int | None:
        data = self._combo.currentData()
        return int(data) if data is not None else None

    def _on_project_changed(self) -> None:
        pid = self._current_project_id()
        if pid is not None:
            self._load_rows(pid)

    def _load_rows(self, project_id: int) -> None:
        with self.ctx.database.session() as session:
            rows = ProductRepository(session).list_rows(project_id)
            items = [ProductRow.from_cached(row) for row in rows]
        self._table.load_rows(items)
        self._stack.setCurrentWidget(self._table if items else self._empty)

    def _on_selection_changed(self, count: int) -> None:
        self._selection_label.setText(f"{count} انتخاب‌شده")
        self._btn_next.setEnabled(count > 0)

    def _show_detail(self, item_id: int) -> None:
        from woochin.ui.windows.product_detail import ProductDetailDialog

        with self.ctx.database.session() as session:
            row = ProductRepository(session).get(item_id)
            product = row_to_product(row) if row is not None else None
        if product is None:
            return
        dialog = ProductDetailDialog(product, item_id, self.ctx, self)
        if dialog.exec():  # پس از ذخیرهٔ تغییرات، جدول را تازه کن
            pid = self._current_project_id()
            if pid is not None:
                self._load_rows(pid)
