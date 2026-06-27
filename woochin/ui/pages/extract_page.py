"""صفحهٔ استخراج: انتخاب اتصال، فیلترها، اجرا با پیشرفت زنده و امکان لغو."""

from __future__ import annotations

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QMessageBox,
    QProgressBar,
    QSpinBox,
)

from woochin.core.pipeline import ExtractionFilters, ExtractionResult
from woochin.core.storage import ProjectKind, ProjectRepository
from woochin.ui.factories import make_source
from woochin.ui.widgets.common import (
    card,
    form_layout,
    h_row,
    heading,
    icon_button,
    make_button,
    muted_label,
)
from woochin.ui.workers import ExtractionWorker

from .base_page import BasePage, scroll_body


class ExtractPage(BasePage):
    open_products = pyqtSignal(int)
    extraction_done = pyqtSignal()
    navigate_to = pyqtSignal(str)

    def __init__(self, context) -> None:
        super().__init__(context)
        self._worker: ExtractionWorker | None = None

        body = scroll_body(self)
        body.addWidget(self._build_source_card())
        body.addWidget(self._build_filters_card())
        body.addWidget(self._build_run_card())
        body.addStretch(1)

    # ── کارت منبع و پروژه ───────────────────────────────────────
    def _build_source_card(self):
        frame, layout = card()
        layout.addWidget(heading("۱) منبع و پروژه", "H3"))
        form = form_layout(10)

        conn_row, conn_layout = h_row(8)
        self._conn = QComboBox()
        conn_layout.addWidget(self._conn, 1)
        self._btn_make_conn = make_button("ساخت اتصال", variant="ghost")
        self._btn_make_conn.clicked.connect(lambda: self.navigate_to.emit("connections"))
        self._btn_make_conn.setVisible(False)
        conn_layout.addWidget(self._btn_make_conn)
        form.addRow("اتصال منبع", conn_row)

        self._project_name = QLineEdit()
        self._project_name.setPlaceholderText("استخراج جدید")
        form.addRow("نام پروژه", self._project_name)
        layout.addLayout(form)

        self._conn_hint = muted_label("")
        layout.addWidget(self._conn_hint)
        return frame

    # ── کارت فیلترها ────────────────────────────────────────────
    def _build_filters_card(self):
        frame, layout = card()
        layout.addWidget(heading("۲) فیلترها", "H3"))
        form = form_layout(10)

        self._limit = QSpinBox()
        self._limit.setRange(0, 1_000_000)
        self._limit.setSpecialValueText("همه")
        form.addRow("حداکثر تعداد", self._limit)

        self._category_id = QSpinBox()
        self._category_id.setRange(0, 10_000_000)
        self._category_id.setSpecialValueText("همه")
        form.addRow("شناسهٔ دسته (API)", self._category_id)

        self._category_slug = QLineEdit()
        self._category_slug.setPlaceholderText("اسلاگ دسته برای اسکرپر (اختیاری)")
        form.addRow("اسلاگ دسته (اسکرپر)", self._category_slug)

        price_row = QHBoxLayout()
        self._min_price = QDoubleSpinBox()
        self._min_price.setRange(0, 1_000_000_000)
        self._min_price.setSpecialValueText("—")
        self._max_price = QDoubleSpinBox()
        self._max_price.setRange(0, 1_000_000_000)
        self._max_price.setSpecialValueText("—")
        price_row.addWidget(self._min_price)
        price_row.addWidget(muted_label("تا"))
        price_row.addWidget(self._max_price)
        form.addRow("بازهٔ قیمت", price_row)

        self._stock = QComboBox()
        self._stock.addItem("همه", "")
        self._stock.addItem("موجود", "instock")
        self._stock.addItem("ناموجود", "outofstock")
        self._stock.addItem("پیش‌خرید", "onbackorder")
        form.addRow("وضعیت موجودی", self._stock)

        self._search = QLineEdit()
        self._search.setPlaceholderText("جست‌وجوی متنی (اختیاری)")
        form.addRow("جست‌وجو", self._search)

        self._max_pages = QSpinBox()
        self._max_pages.setRange(1, 1000)
        self._max_pages.setValue(10)
        form.addRow("اسکرپر: سقف صفحات", self._max_pages)

        self._with_details = QComboBox()
        self._with_details.addItem("بله (دقیق‌تر، کندتر)", True)
        self._with_details.addItem("خیر (سریع، فقط لیستینگ)", False)
        form.addRow("اسکرپر: ورود به صفحهٔ محصول", self._with_details)

        layout.addLayout(form)
        return frame

    # ── کارت اجرا ───────────────────────────────────────────────
    def _build_run_card(self):
        frame, layout = card()
        layout.addWidget(heading("۳) اجرا", "H3"))

        self._progress = QProgressBar()
        self._progress.setRange(0, 1)
        self._progress.setValue(0)
        layout.addWidget(self._progress)

        self._status = muted_label("آمادهٔ شروع.")
        layout.addWidget(self._status)

        buttons, btn_layout = h_row(8)
        self._btn_start = icon_button("شروع استخراج", "play", self.ctx.theme, variant="accent")
        self._btn_start.clicked.connect(self._on_start)
        self._btn_cancel = icon_button("لغو", "stop", self.ctx.theme, variant="danger")
        self._btn_cancel.clicked.connect(self._on_cancel)
        self._btn_cancel.setVisible(False)
        btn_layout.addWidget(self._btn_start)
        btn_layout.addWidget(self._btn_cancel)
        btn_layout.addStretch(1)
        layout.addWidget(buttons)
        return frame

    # ── چرخهٔ حیات ──────────────────────────────────────────────
    def on_show(self) -> None:
        self._reload_connections()

    def _reload_connections(self) -> None:
        current = self._conn.currentText()
        self._conn.clear()
        names = self.ctx.vault.list_names()
        for name in names:
            self._conn.addItem(name)
        if current in names:
            self._conn.setCurrentText(current)
        has = bool(names)
        self._btn_make_conn.setVisible(not has)
        self._conn_hint.setText(
            "" if has else "هیچ اتصالی نیست — ابتدا در صفحهٔ «اتصال‌ها» یکی بسازید."
        )

    # ── شروع ────────────────────────────────────────────────────
    def _on_start(self) -> None:
        name = self._conn.currentText()
        if not name:
            self.toast("ابتدا یک اتصال منبع بسازید.", "error")
            self.navigate_to.emit("connections")
            return
        creds = self.ctx.vault.load(name)
        if creds is None:
            self.toast("بارگذاری اتصال ناموفق بود.", "error")
            return
        if creds.auth_type == "wp_app_password":
            self.toast("این اتصال مقصد است؛ یک اتصال API یا اسکرپر انتخاب کنید.", "error")
            return

        project_name = self._project_name.text().strip() or "استخراج جدید"
        with self.ctx.database.session() as session:
            project = ProjectRepository(session).create(
                project_name,
                kind=ProjectKind.EXTRACTION,
                source_type=creds.auth_type,
                base_url=creds.base_url,
            )
            project_id = project.id

        filters = self._collect_filters()
        settings = self.ctx.settings
        with_details = bool(self._with_details.currentData())
        max_pages = self._max_pages.value()

        def factory(c=creds):
            return make_source(
                c, settings, scraper_with_details=with_details, scraper_max_pages=max_pages
            )

        self._worker = ExtractionWorker(factory, self.ctx.database, project_id, filters)
        self._worker.progress.connect(self._on_progress)
        self._worker.finished_result.connect(lambda res, pid=project_id: self._on_finished(res, pid))
        self._worker.failed.connect(self._on_failed)
        self._worker.finished.connect(self._worker.deleteLater)

        self._set_running(True)
        self._progress.setRange(0, 0)
        self._status.setText("در حال استخراج…")
        self._worker.start()

    def _collect_filters(self) -> ExtractionFilters:
        return ExtractionFilters(
            limit=self._limit.value() or None,
            category_id=self._category_id.value() or None,
            category_slug=self._category_slug.text().strip() or None,
            min_price=self._min_price.value() or None,
            max_price=self._max_price.value() or None,
            stock_status=self._stock.currentData() or None,
            search=self._search.text().strip() or None,
        )

    # ── سیگنال‌های worker ───────────────────────────────────────
    def _on_progress(self, done: int, total: object, message: str) -> None:
        if isinstance(total, int) and total > 0:
            self._progress.setRange(0, total)
            self._progress.setValue(done)
            self._status.setText(f"{done} از {total} — {message}")
        else:
            self._progress.setRange(0, 0)
            self._status.setText(f"{done} محصول — {message}")

    def _on_finished(self, result: ExtractionResult, project_id: int) -> None:
        self._set_running(False)
        self._progress.setRange(0, 1)
        self._progress.setValue(1)
        self._worker = None
        self.extraction_done.emit()

        if result.error:
            self._set_status_color(self.ctx.theme.palette.danger)
            self._status.setText(f"خطا: {result.error}")
            self.toast("استخراج با خطا متوقف شد.", "error")
            return

        self._set_status_color(self.ctx.theme.palette.success)
        summary = (
            f"دریافت {result.total_emitted} محصول "
            f"(درج {result.inserted}، به‌روزرسانی {result.updated})."
        )
        if result.cancelled:
            summary = "استخراج لغو شد. " + summary
        self._status.setText(summary)
        self.toast("استخراج کامل شد.", "success")

        reply = QMessageBox.question(
            self,
            "استخراج کامل شد",
            summary + "\n\nمحصولات این پروژه نمایش داده شود؟",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.open_products.emit(project_id)

    def _on_failed(self, message: str) -> None:
        self._set_running(False)
        self._progress.setRange(0, 1)
        self._progress.setValue(0)
        self._worker = None
        self._set_status_color(self.ctx.theme.palette.danger)
        self._status.setText(message)
        self.toast("خطا در استخراج.", "error")

    def _on_cancel(self) -> None:
        if self._worker is not None:
            self._worker.cancel()
            self._btn_cancel.setEnabled(False)
            self._status.setText("در حال لغو…")

    def _set_running(self, running: bool) -> None:
        self._btn_start.setEnabled(not running)
        self._btn_cancel.setVisible(running)
        self._btn_cancel.setEnabled(running)
        self._set_status_color("")

    def _set_status_color(self, color: str) -> None:
        self._status.setStyleSheet(f"color:{color};" if color else "")
