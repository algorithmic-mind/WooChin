"""صفحهٔ مدیریت پروژه‌ها: فهرست، نمایش محصولات و حذف کامل."""

from __future__ import annotations

from dataclasses import dataclass

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QMessageBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from woochin.core.storage import ProjectRepository
from woochin.ui.widgets.common import (
    badge,
    h_row,
    icon_button,
    muted_label,
    static_icon_button,
)
from woochin.ui.widgets.empty_state import EmptyState

from .base_page import BasePage, fixed_body

_KIND_FA = {"extraction": "استخراج", "import": "ایمپورت"}
_COLUMNS = ["نام", "نوع", "منبع", "تعداد محصول", "تاریخ ایجاد", "عملیات"]


@dataclass
class _ProjItem:
    id: int
    name: str
    kind: str
    source_type: str
    count: int
    created: str


class ProjectsPage(BasePage):
    open_products = pyqtSignal(int)
    navigate_to = pyqtSignal(str)

    def __init__(self, context) -> None:
        super().__init__(context)
        body = fixed_body(self)

        toolbar, toolbar_layout = h_row(8)
        self._count_badge = badge("۰ پروژه")
        toolbar_layout.addWidget(self._count_badge)
        toolbar_layout.addStretch(1)
        btn_refresh = icon_button("تازه‌سازی", "refresh", self.ctx.theme)
        btn_refresh.clicked.connect(self.load)
        btn_new = icon_button("استخراج جدید", "plus", self.ctx.theme, variant="accent")
        btn_new.clicked.connect(lambda: self.navigate_to.emit("extract"))
        toolbar_layout.addWidget(btn_refresh)
        toolbar_layout.addWidget(btn_new)
        body.addWidget(toolbar)

        self._empty = EmptyState(
            "projects",
            "هنوز پروژه‌ای ندارید",
            "برای شروع، ابتدا یک «اتصال» به سایت مبدأ بسازید و سپس محصولات را استخراج کنید.",
            action_text="ساخت اتصال",
            theme=self.ctx.theme,
        )
        self._empty.action_clicked.connect(lambda: self.navigate_to.emit("connections"))
        body.addWidget(self._empty, 1)

        self._table = self._build_table()
        body.addWidget(self._table, 1)

    def _build_table(self) -> QTableWidget:
        table = QTableWidget(0, len(_COLUMNS))
        table.setHorizontalHeaderLabels(_COLUMNS)
        table.verticalHeader().setVisible(False)
        table.setAlternatingRowColors(True)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setShowGrid(False)
        table.verticalHeader().setDefaultSectionSize(54)
        header = table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for col in range(1, len(_COLUMNS)):
            header.setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
        return table

    def on_show(self) -> None:
        self.load()

    def load(self) -> None:
        items: list[_ProjItem] = []
        with self.ctx.database.session() as session:
            repo = ProjectRepository(session)
            for project in repo.list():
                items.append(
                    _ProjItem(
                        id=project.id,
                        name=project.name,
                        kind=project.kind,
                        source_type=project.source_type or "—",
                        count=repo.product_count(project.id),
                        created=project.created_at.strftime("%Y-%m-%d %H:%M"),
                    )
                )
        self._render(items)

    def _render(self, items: list[_ProjItem]) -> None:
        self._count_badge.setText(f"{len(items)} پروژه")
        self._empty.setVisible(not items)
        self._table.setVisible(bool(items))
        self._table.setRowCount(0)
        for item in items:
            self._append(item)

    def _append(self, item: _ProjItem) -> None:
        r = self._table.rowCount()
        self._table.insertRow(r)
        self._table.setItem(r, 0, QTableWidgetItem(item.name))
        self._table.setItem(r, 1, QTableWidgetItem(_KIND_FA.get(item.kind, item.kind)))
        self._table.setItem(r, 2, QTableWidgetItem(item.source_type))
        count_item = QTableWidgetItem(str(item.count))
        count_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        self._table.setItem(r, 3, count_item)
        self._table.setItem(r, 4, QTableWidgetItem(item.created))

        palette = self.ctx.theme.palette
        actions = QWidget()
        lay = QHBoxLayout(actions)
        lay.setContentsMargins(4, 4, 4, 4)
        lay.setSpacing(6)
        btn_view = static_icon_button("نمایش", "eye", palette, variant="ghost")
        btn_view.clicked.connect(lambda _c, pid=item.id: self.open_products.emit(pid))
        btn_delete = static_icon_button("حذف", "trash", palette, variant="danger")
        btn_delete.clicked.connect(lambda _c, it=item: self._confirm_delete(it))
        lay.addWidget(btn_view)
        lay.addWidget(btn_delete)
        self._table.setCellWidget(r, 5, actions)

    def _confirm_delete(self, item: _ProjItem) -> None:
        reply = QMessageBox.question(
            self,
            "حذف پروژه",
            f"آیا «{item.name}» و هر {item.count} محصول مرتبط آن برای همیشه حذف شود؟",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        with self.ctx.database.session() as session:
            ProjectRepository(session).delete(item.id)
        self.toast(f"پروژهٔ «{item.name}» حذف شد.", "success")
        self.load()
