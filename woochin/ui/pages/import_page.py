"""صفحهٔ import معکوس (فاز ۴): درج محصولات یک پروژه در مقصد ووکامرس."""

from __future__ import annotations

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QComboBox, QMessageBox, QProgressBar

from woochin.core.connectors.target import ImportOptions
from woochin.core.pipeline import ImportResult
from woochin.core.storage import (
    ImportItemRepository,
    MappingProfileRepository,
    ProjectRepository,
)
from woochin.ui.factories import make_target
from woochin.ui.widgets.common import (
    badge,
    card,
    form_layout,
    h_row,
    heading,
    icon_button,
    muted_label,
)
from woochin.ui.workers import CategoriesWorker, ImportWorker

from .base_page import BasePage, scroll_body

_IMAGE_MODES = [
    ("upload", "آپلود واقعی به مقصد (امن‌تر، پیش‌فرض)"),
    ("sideload", "ارسال URL مبدأ — sideload (سریع‌تر)"),
    ("none", "بدون تصویر"),
]
_DUP_MODES = [
    ("skip", "رد کردن SKU تکراری (skip)"),
    ("update", "به‌روزرسانی موجود (update)"),
    ("create", "ساخت جدید (create)"),
]


class ImportPage(BasePage):
    navigate_to = pyqtSignal(str)

    def __init__(self, context) -> None:
        super().__init__(context)
        self._worker: ImportWorker | None = None
        self._cat_worker: CategoriesWorker | None = None
        self._project_ids: list[int] = []

        body = scroll_body(self)
        body.addWidget(self._build_source_card())
        body.addWidget(self._build_options_card())
        body.addWidget(self._build_run_card())
        body.addStretch(1)

    # ── کارت مبدأ و مقصد ────────────────────────────────────────
    def _build_source_card(self):
        frame, layout = card()
        layout.addWidget(heading("۱) مبدأ و مقصد", "H3"))
        form = form_layout(10)

        self._project = QComboBox()
        self._project.currentIndexChanged.connect(self._refresh_summary)
        form.addRow("پروژهٔ مبدأ", self._project)

        self._target = QComboBox()
        form.addRow("اتصال مقصد", self._target)

        self._profile = QComboBox()
        form.addRow("پروفایل نگاشت", self._profile)
        layout.addLayout(form)

        self._hint = muted_label("")
        layout.addWidget(self._hint)
        return frame

    # ── کارت گزینه‌ها ───────────────────────────────────────────
    def _build_options_card(self):
        frame, layout = card()
        layout.addWidget(heading("۲) گزینه‌ها", "H3"))
        form = form_layout(10)

        self._image_mode = QComboBox()
        for value, label in _IMAGE_MODES:
            self._image_mode.addItem(label, value)
        form.addRow("حالت تصویر", self._image_mode)

        self._dup_mode = QComboBox()
        for value, label in _DUP_MODES:
            self._dup_mode.addItem(label, value)
        form.addRow("محصول تکراری", self._dup_mode)

        cat_row, cat_layout = h_row(8)
        self._dest_category = QComboBox()
        self._dest_category.addItem("ساخت خودکار از مبدأ", None)
        cat_layout.addWidget(self._dest_category, 1)
        self._btn_fetch_cat = icon_button("دریافت دسته‌های مقصد", "refresh", self.ctx.theme)
        self._btn_fetch_cat.clicked.connect(self._on_fetch_categories)
        cat_layout.addWidget(self._btn_fetch_cat)
        form.addRow("دستهٔ مقصد", cat_row)

        layout.addLayout(form)
        return frame

    # ── کارت اجرا ───────────────────────────────────────────────
    def _build_run_card(self):
        frame, layout = card()
        layout.addWidget(heading("۳) اجرا", "H3"))

        summary_row, summary_layout = h_row(8)
        summary_layout.addWidget(muted_label("صف:"))
        self._badge_pending = badge("در انتظار ۰")
        self._badge_success = badge("موفق ۰", accent=True)
        self._badge_failed = badge("ناموفق ۰")
        summary_layout.addWidget(self._badge_pending)
        summary_layout.addWidget(self._badge_success)
        summary_layout.addWidget(self._badge_failed)
        summary_layout.addStretch(1)
        btn_reset = icon_button("ریست صف", "trash", self.ctx.theme)
        btn_reset.clicked.connect(self._on_reset)
        summary_layout.addWidget(btn_reset)
        layout.addWidget(summary_row)

        self._progress = QProgressBar()
        self._progress.setRange(0, 1)
        self._progress.setValue(0)
        layout.addWidget(self._progress)

        self._status = muted_label("آمادهٔ شروع.")
        layout.addWidget(self._status)

        buttons, btn_layout = h_row(8)
        self._btn_start = icon_button("شروع ایمپورت", "import", self.ctx.theme, variant="accent")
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
        self._reload_projects()
        self._reload_targets()
        self._reload_profiles()
        self._refresh_summary()

    def _reload_projects(self) -> None:
        selected = self._current_project_id()
        self._project.blockSignals(True)
        self._project.clear()
        self._project_ids = []
        with self.ctx.database.session() as session:
            for project in ProjectRepository(session).list():
                self._project.addItem(f"{project.name}  (#{project.id})", project.id)
                self._project_ids.append(project.id)
        if selected in self._project_ids:
            self._project.setCurrentIndex(self._project_ids.index(selected))
        self._project.blockSignals(False)

    def _reload_targets(self) -> None:
        self._target.clear()
        for name in self.ctx.vault.list_names():
            self._target.addItem(name)
        if not self._project_ids:
            self._hint.setText("هنوز پروژه‌ای برای ایمپورت نیست — ابتدا یک استخراج انجام دهید.")
        elif self._target.count() == 0:
            self._hint.setText("اتصال مقصد ووکامرس بسازید (نوع «ووکامرس مقصد»).")
        else:
            self._hint.setText("")

    def _reload_profiles(self) -> None:
        self._profile.clear()
        self._profile.addItem("بدون نگاشت", "")
        with self.ctx.database.session() as session:
            for name in MappingProfileRepository(session).list_names():
                self._profile.addItem(name, name)

    def _current_project_id(self) -> int | None:
        data = self._project.currentData()
        return int(data) if data is not None else None

    def _refresh_summary(self) -> None:
        pid = self._current_project_id()
        if pid is None:
            return
        with self.ctx.database.session() as session:
            summary = ImportItemRepository(session).summary(pid)
        self._badge_pending.setText(f"در انتظار {summary.get('pending', 0)}")
        self._badge_success.setText(f"موفق {summary.get('success', 0)}")
        self._badge_failed.setText(f"ناموفق {summary.get('failed', 0)}")

    # ── دریافت دسته‌های مقصد ────────────────────────────────────
    def _on_fetch_categories(self) -> None:
        target_name = self._target.currentText()
        if not target_name:
            self.toast("ابتدا اتصال مقصد را انتخاب کنید.", "error")
            return
        creds = self.ctx.vault.load(target_name)
        if creds is None or creds.auth_type not in ("woo_api", "woo_target"):
            self.toast("یک اتصال مقصد ووکامرس انتخاب کنید.", "error")
            return

        settings = self.ctx.settings

        def factory(c=creds):
            return make_target(c, settings, ImportOptions())

        self._btn_fetch_cat.setEnabled(False)
        self.toast("در حال دریافت دسته‌های مقصد…", "info")
        self._cat_worker = CategoriesWorker(factory)
        self._cat_worker.finished_result.connect(self._on_categories_loaded)
        self._cat_worker.failed.connect(self._on_categories_failed)
        self._cat_worker.finished.connect(self._cat_worker.deleteLater)
        self._cat_worker.start()

    def _on_categories_loaded(self, categories) -> None:
        self._btn_fetch_cat.setEnabled(True)
        self._dest_category.clear()
        self._dest_category.addItem("ساخت خودکار از مبدأ", None)
        for cid, name in categories:
            self._dest_category.addItem(f"{name}  (#{cid})", cid)
        self.toast(f"{len(categories)} دسته از مقصد دریافت شد.", "success")
        self._cat_worker = None

    def _on_categories_failed(self, message: str) -> None:
        self._btn_fetch_cat.setEnabled(True)
        self.toast(message, "error")
        self._cat_worker = None

    # ── شروع ────────────────────────────────────────────────────
    def _on_start(self) -> None:
        pid = self._current_project_id()
        if pid is None:
            self.toast("ابتدا یک پروژهٔ مبدأ انتخاب کنید.", "error")
            return
        target_name = self._target.currentText()
        if not target_name:
            self.toast("اتصال مقصد را انتخاب کنید.", "error")
            self.navigate_to.emit("connections")
            return
        creds = self.ctx.vault.load(target_name)
        if creds is None:
            self.toast("بارگذاری اتصال مقصد ناموفق بود.", "error")
            return
        if creds.auth_type not in ("woo_api", "woo_target"):
            self.toast("یک اتصال مقصد ووکامرس انتخاب کنید.", "error")
            return

        image_mode = self._image_mode.currentData()
        if image_mode == "upload" and not (creds.wp_username and creds.wp_app_password):
            self.toast("بدون Application Password، تصاویر به‌صورت sideload ارسال می‌شوند.", "info")

        options = ImportOptions(
            image_mode=image_mode,
            duplicate_mode=self._dup_mode.currentData(),
        )
        dest_category = self._dest_category.currentData()
        if dest_category is not None:
            options.category_mode = "fixed"
            options.default_category_id = int(dest_category)

        profile = None
        profile_name = self._profile.currentData()
        if profile_name:
            with self.ctx.database.session() as session:
                profile = MappingProfileRepository(session).load(profile_name)

        settings = self.ctx.settings

        def factory(c=creds, o=options):
            return make_target(c, settings, o)

        self._worker = ImportWorker(
            factory, self.ctx.database, pid, mapping_profile=profile
        )
        self._worker.progress.connect(self._on_progress)
        self._worker.finished_result.connect(self._on_finished)
        self._worker.failed.connect(self._on_failed)
        self._worker.finished.connect(self._worker.deleteLater)

        self._set_running(True)
        self._progress.setRange(0, 0)
        self._status.setText("در حال ایمپورت…")
        self._worker.start()

    # ── سیگنال‌ها ───────────────────────────────────────────────
    def _on_progress(self, done: int, total: object, message: str) -> None:
        if isinstance(total, int) and total > 0:
            self._progress.setRange(0, total)
            self._progress.setValue(done)
            self._status.setText(f"{done} از {total} — {message}")
        else:
            self._status.setText(message)

    def _on_finished(self, result: ImportResult) -> None:
        self._set_running(False)
        self._progress.setRange(0, 1)
        self._progress.setValue(1)
        self._worker = None
        self._refresh_summary()

        summary = (
            f"ساخت {result.created}، به‌روزرسانی {result.updated}، "
            f"رد {result.skipped}، ناموفق {result.failed}."
        )
        if result.cancelled:
            summary = "ایمپورت لغو شد. " + summary
        self._status.setText(summary)
        if result.failed:
            self.toast(f"ایمپورت با {result.failed} خطا پایان یافت (قابل ادامه).", "error")
        else:
            self.toast("ایمپورت کامل شد.", "success")

    def _on_failed(self, message: str) -> None:
        self._set_running(False)
        self._progress.setRange(0, 1)
        self._progress.setValue(0)
        self._worker = None
        self._status.setText(message)
        self.toast("خطا در ایمپورت.", "error")

    def _on_cancel(self) -> None:
        if self._worker is not None:
            self._worker.cancel()
            self._btn_cancel.setEnabled(False)
            self._status.setText("در حال لغو…")

    def _on_reset(self) -> None:
        pid = self._current_project_id()
        if pid is None:
            return
        reply = QMessageBox.question(
            self, "ریست صف", "وضعیت صف ایمپورت این پروژه پاک شود تا از ابتدا انجام شود؟"
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        with self.ctx.database.session() as session:
            ImportItemRepository(session).reset(pid)
        self._refresh_summary()
        self.toast("صف ایمپورت پاک شد.", "success")

    def _set_running(self, running: bool) -> None:
        self._btn_start.setEnabled(not running)
        self._btn_cancel.setVisible(running)
        self._btn_cancel.setEnabled(running)
