"""جدول محصولات کش‌شده با چک‌باکس انتخاب، جست‌وجو و پیش‌نمایش تصویر."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QImage, QPixmap
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from .common import make_button, muted_label
from .image_loader import ImageLoader

_TYPE_FA = {"simple": "ساده", "variable": "متنوع", "grouped": "گروهی", "external": "خارجی"}
_STOCK_FA = {"instock": "موجود", "outofstock": "ناموجود", "onbackorder": "پیش‌خرید"}
_STATUS_FA = {"publish": "منتشر", "draft": "پیش‌نویس", "pending": "در انتظار", "private": "خصوصی"}

_COLUMNS = ["", "تصویر", "نام", "SKU", "نوع", "قیمت", "موجودی", "وضعیت"]


@dataclass
class ProductRow:
    """دادهٔ تخت یک ردیف (جدا از ORM تا پس از بستن session امن بماند)."""

    id: int
    name: str
    sku: str
    type: str
    price: str
    stock: str
    status: str
    thumbnail: str

    @classmethod
    def from_cached(cls, row: Any) -> "ProductRow":
        payload = row.payload or {}
        return cls(
            id=row.id,
            name=row.name,
            sku=row.sku,
            type=row.type,
            price=row.sale_price or row.regular_price or "",
            stock=str(payload.get("stock_status", "")),
            status=row.status,
            thumbnail=row.thumbnail,
        )


class ProductTable(QWidget):
    """جدول محصولات با قابلیت انتخاب چندتایی."""

    selection_changed = pyqtSignal(int)  # تعداد انتخاب‌شده
    row_double_clicked = pyqtSignal(int)  # شناسهٔ محصول

    def __init__(self) -> None:
        super().__init__()
        self._loader = ImageLoader(size=40)
        self._loader.loaded.connect(self._on_image_loaded)
        self._thumb_targets: dict[str, list[QLabel]] = {}
        self._all_rows: list[ProductRow] = []

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(10)

        # نوار ابزار بالا
        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)
        self._search = QLineEdit()
        self._search.setPlaceholderText("🔍  جست‌وجو در نام یا SKU…")
        self._search.textChanged.connect(self._apply_search)
        self._search.setClearButtonEnabled(True)
        toolbar.addWidget(self._search, 1)

        self._btn_all = make_button("انتخاب همه")
        self._btn_all.clicked.connect(lambda: self._set_all_checked(True))
        self._btn_none = make_button("لغو انتخاب")
        self._btn_none.clicked.connect(lambda: self._set_all_checked(False))
        toolbar.addWidget(self._btn_all)
        toolbar.addWidget(self._btn_none)
        outer.addLayout(toolbar)

        # جدول
        self._table = QTableWidget(0, len(_COLUMNS))
        self._table.setHorizontalHeaderLabels(_COLUMNS)
        self._table.verticalHeader().setVisible(False)
        self._table.setAlternatingRowColors(True)
        self._table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._table.setShowGrid(False)
        self._table.itemChanged.connect(self._on_item_changed)
        self._table.cellDoubleClicked.connect(self._on_double_clicked)
        self._table.verticalHeader().setDefaultSectionSize(48)

        header = self._table.horizontalHeader()
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)  # نام کشسان
        for col in (0, 1, 3, 4, 5, 6, 7):
            header.setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
        outer.addWidget(self._table, 1)

        self._status = muted_label("هنوز محصولی بارگذاری نشده است.")
        outer.addWidget(self._status)

    # ── بارگذاری داده ───────────────────────────────────────────
    def load_rows(self, rows: list[ProductRow]) -> None:
        self._all_rows = rows
        self._thumb_targets.clear()
        self._render(rows)

    def _render(self, rows: list[ProductRow]) -> None:
        self._table.blockSignals(True)
        self._table.setRowCount(0)
        for row in rows:
            self._append_row(row)
        self._table.blockSignals(False)
        self._update_status()

    def _append_row(self, row: ProductRow) -> None:
        r = self._table.rowCount()
        self._table.insertRow(r)

        # ستون چک‌باکس (شناسهٔ محصول در UserRole ذخیره می‌شود)
        check = QTableWidgetItem()
        check.setFlags(Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled)
        check.setCheckState(Qt.CheckState.Unchecked)
        check.setData(Qt.ItemDataRole.UserRole, row.id)
        self._table.setItem(r, 0, check)

        # تصویر بندانگشتی
        thumb = QLabel("📦")
        thumb.setAlignment(Qt.AlignmentFlag.AlignCenter)
        thumb.setFixedSize(42, 42)
        self._table.setCellWidget(r, 1, thumb)
        if row.thumbnail:
            self._thumb_targets.setdefault(row.thumbnail, []).append(thumb)
            self._loader.request(row.thumbnail)

        self._table.setItem(r, 2, QTableWidgetItem(row.name))
        self._table.setItem(r, 3, QTableWidgetItem(row.sku or "—"))
        self._table.setItem(r, 4, QTableWidgetItem(_TYPE_FA.get(row.type, row.type)))
        self._table.setItem(r, 5, QTableWidgetItem(row.price or "—"))
        self._table.setItem(r, 6, QTableWidgetItem(_STOCK_FA.get(row.stock, "—")))
        self._table.setItem(r, 7, QTableWidgetItem(_STATUS_FA.get(row.status, row.status)))

    # ── جست‌وجو ─────────────────────────────────────────────────
    def _apply_search(self, text: str) -> None:
        needle = text.strip().lower()
        if not needle:
            self._render(self._all_rows)
            return
        filtered = [
            row
            for row in self._all_rows
            if needle in row.name.lower() or needle in (row.sku or "").lower()
        ]
        self._render(filtered)

    # ── انتخاب ──────────────────────────────────────────────────
    def _set_all_checked(self, checked: bool) -> None:
        state = Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked
        self._table.blockSignals(True)
        for r in range(self._table.rowCount()):
            item = self._table.item(r, 0)
            if item is not None:
                item.setCheckState(state)
        self._table.blockSignals(False)
        self._update_status()

    def _on_item_changed(self, item: QTableWidgetItem) -> None:
        if item.column() == 0:
            self._update_status()

    def _on_double_clicked(self, row: int, _col: int) -> None:
        item = self._table.item(row, 0)
        if item is not None:
            self.row_double_clicked.emit(int(item.data(Qt.ItemDataRole.UserRole)))

    def selected_ids(self) -> list[int]:
        ids: list[int] = []
        for r in range(self._table.rowCount()):
            item = self._table.item(r, 0)
            if item is not None and item.checkState() == Qt.CheckState.Checked:
                ids.append(int(item.data(Qt.ItemDataRole.UserRole)))
        return ids

    def _update_status(self) -> None:
        visible = self._table.rowCount()
        selected = len(self.selected_ids())
        total = len(self._all_rows)
        self._status.setText(
            f"نمایش {visible} از {total} محصول — {selected} مورد انتخاب شده است."
        )
        self.selection_changed.emit(selected)

    # ── تصویر ───────────────────────────────────────────────────
    def _on_image_loaded(self, url: str, image: QImage) -> None:
        if image.isNull():
            return
        pixmap = QPixmap.fromImage(image)
        for label in self._thumb_targets.get(url, []):
            label.setText("")
            label.setPixmap(pixmap)
