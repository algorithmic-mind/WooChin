"""حالت ساده: آلرت خوش‌آمد + ویزارد گام‌به‌گام (استخراج سریع و آپلود).

این حالت برای کاربرانی است که می‌خواهند بدون درگیرشدن با جزئیات، در چند گام
محصولات را از مبدأ بگیرند و به مقصد آپلود کنند.
"""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QSpinBox,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from woochin.core.connectors.target import ImportOptions
from woochin.core.pipeline import ExtractionFilters
from woochin.core.storage import ProjectKind, ProjectRepository
from woochin.ui.factories import make_source, make_target
from woochin.ui.widgets.common import card, form_layout, heading, make_button, muted_label
from woochin.ui.widgets.stepper import Stepper
from woochin.ui.workers import ExtractionWorker, ImportWorker

_IMAGE_MODES = [
    ("upload", "آپلود واقعی (پیش‌فرض)"),
    ("sideload", "ارسال URL (sideload)"),
    ("none", "بدون تصویر"),
]

_FA_DIGITS = {str(i): d for i, d in enumerate("۰۱۲۳۴۵۶۷۸۹")}


def _fa_step(n: int) -> str:
    return "".join(_FA_DIGITS.get(ch, ch) for ch in str(n))


class WelcomeDialog(QDialog):
    """آلرت خوش‌آمد که کاربر را به حالت ساده هدایت می‌کند."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("به ووچین خوش آمدید")
        self.setMinimumWidth(460)
        self.start_simple = False
        self.dont_show = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 24, 26, 20)
        layout.setSpacing(12)

        layout.addWidget(heading("👋 به ووچین خوش آمدید", "H2"))
        layout.addWidget(
            muted_label(
                "اگر تازه‌وارد هستید، «حالت ساده» شما را گام‌به‌گام راهنمایی می‌کند تا "
                "به‌سرعت محصولات را از سایت مبدأ استخراج و در مقصد آپلود کنید.\n\n"
                "حالت پیشرفته همهٔ امکانات (نگاشت، فیلترها، صف) را در اختیار شما می‌گذارد."
            )
        )

        self._dont_show = QCheckBox("دیگر این پیام را نشان نده")
        layout.addWidget(self._dont_show)

        buttons = QHBoxLayout()
        btn_advanced = make_button("حالت پیشرفته")
        btn_advanced.clicked.connect(self._choose_advanced)
        btn_simple = make_button("شروع سریع (حالت ساده)", variant="accent")
        btn_simple.clicked.connect(self._choose_simple)
        buttons.addWidget(btn_simple)
        buttons.addWidget(btn_advanced)
        buttons.addStretch(1)
        layout.addLayout(buttons)

    def _choose_simple(self) -> None:
        self.start_simple = True
        self.dont_show = self._dont_show.isChecked()
        self.accept()

    def _choose_advanced(self) -> None:
        self.start_simple = False
        self.dont_show = self._dont_show.isChecked()
        self.accept()


class WizardDialog(QDialog):
    """ویزارد چهارگامی: مبدأ → استخراج → مقصد → ایمپورت."""

    STEPS = ["مبدأ", "استخراج", "مقصد", "ایمپورت"]

    def __init__(self, context, parent=None) -> None:
        super().__init__(parent)
        self.ctx = context
        self.setWindowTitle("حالت ساده — استخراج و آپلود سریع")
        self.setMinimumSize(640, 540)

        self._step = 0
        self._project_id: int | None = None
        self._worker = None

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 18)
        root.setSpacing(14)

        self._title = heading("", "H2")
        root.addWidget(self._title)
        self._stepper = Stepper(self.ctx.theme)
        self._stepper.set_steps(self.STEPS)
        root.addWidget(self._stepper)

        self._stack = QStackedWidget()
        self._stack.addWidget(self._build_source_step())
        self._stack.addWidget(self._build_extract_step())
        self._stack.addWidget(self._build_target_step())
        self._stack.addWidget(self._build_import_step())
        root.addWidget(self._stack, 1)

        nav = QHBoxLayout()
        self._btn_back = make_button("قبلی")
        self._btn_back.clicked.connect(self._go_back)
        self._btn_next = make_button("بعدی", variant="accent")
        self._btn_next.clicked.connect(self._go_next)
        nav.addWidget(self._btn_next)
        nav.addWidget(self._btn_back)
        nav.addStretch(1)
        btn_close = make_button("بستن")
        btn_close.clicked.connect(self.reject)
        nav.addWidget(btn_close)
        root.addLayout(nav)

        self._set_step(0)

    # ── گام‌ها ───────────────────────────────────────────────────
    def _build_source_step(self) -> QWidget:
        frame, layout = card()
        layout.addWidget(muted_label("اتصال سایت مبدأ و تعداد محصول را انتخاب کنید."))
        form = form_layout(10)
        self._source = QComboBox()
        form.addRow("اتصال مبدأ", self._source)
        self._limit = QSpinBox()
        self._limit.setRange(1, 100000)
        self._limit.setValue(20)
        form.addRow("تعداد محصول", self._limit)
        layout.addLayout(form)
        self._source_hint = muted_label("")
        layout.addWidget(self._source_hint)
        layout.addStretch(1)
        return frame

    def _build_extract_step(self) -> QWidget:
        frame, layout = card()
        layout.addWidget(muted_label("در حال استخراج محصولات از مبدأ…"))
        self._ext_progress = QProgressBar()
        self._ext_progress.setRange(0, 0)
        layout.addWidget(self._ext_progress)
        self._ext_status = muted_label("")
        layout.addWidget(self._ext_status)
        layout.addStretch(1)
        return frame

    def _build_target_step(self) -> QWidget:
        frame, layout = card()
        layout.addWidget(muted_label("اتصال سایت مقصد و حالت آپلود تصویر را انتخاب کنید."))
        form = form_layout(10)
        self._target = QComboBox()
        form.addRow("اتصال مقصد", self._target)
        self._image_mode = QComboBox()
        for value, label in _IMAGE_MODES:
            self._image_mode.addItem(label, value)
        form.addRow("حالت تصویر", self._image_mode)
        layout.addLayout(form)
        self._target_hint = muted_label("")
        layout.addWidget(self._target_hint)
        layout.addStretch(1)
        return frame

    def _build_import_step(self) -> QWidget:
        frame, layout = card()
        layout.addWidget(muted_label("در حال آپلود محصولات به مقصد…"))
        self._imp_progress = QProgressBar()
        self._imp_progress.setRange(0, 0)
        layout.addWidget(self._imp_progress)
        self._imp_status = muted_label("")
        layout.addWidget(self._imp_status)
        layout.addStretch(1)
        return frame

    # ── ناوبری ──────────────────────────────────────────────────
    def _set_step(self, step: int) -> None:
        self._step = step
        self._stack.setCurrentIndex(step)
        self._title.setText(f"گام {_fa_step(step + 1)}: {self.STEPS[step]}")
        self._stepper.set_current(step)
        self._btn_back.setEnabled(step in (2,))  # فقط از «مقصد» می‌توان به عقب بازگشت امن
        self._btn_next.setVisible(step in (0, 2))
        self._btn_next.setText("بعدی")

        if step == 0:
            self._populate_sources()
        elif step == 1:
            self._start_extract()
        elif step == 2:
            self._populate_targets()
        elif step == 3:
            self._start_import()

    def _go_next(self) -> None:
        if self._step == 0:
            if not self._source.currentText():
                self.ctx.toast and self.ctx.toast.show("ابتدا یک اتصال مبدأ بسازید.", kind="error")
                return
            self._set_step(1)
        elif self._step == 2:
            if not self._target.currentText():
                self.ctx.toast and self.ctx.toast.show("ابتدا یک اتصال مقصد بسازید.", kind="error")
                return
            self._set_step(3)

    def _go_back(self) -> None:
        if self._step == 2:
            self._set_step(0)

    # ── استخراج ─────────────────────────────────────────────────
    def _populate_sources(self) -> None:
        self._source.clear()
        names = self.ctx.vault.list_names()
        for name in names:
            self._source.addItem(name)
        self._source_hint.setText("" if names else "هیچ اتصالی نیست؛ ابتدا در «اتصال‌ها» بسازید.")
        self._btn_next.setEnabled(bool(names))

    def _start_extract(self) -> None:
        self._btn_next.setVisible(False)
        creds = self.ctx.vault.load(self._source.currentText())
        if creds is None or creds.auth_type == "wp_app_password":
            self._ext_status.setText("اتصال مبدأ نامعتبر است.")
            self._set_step(0)
            return

        with self.ctx.database.session() as session:
            project = ProjectRepository(session).create(
                "حالت ساده", kind=ProjectKind.EXTRACTION,
                source_type=creds.auth_type, base_url=creds.base_url,
            )
            self._project_id = project.id

        filters = ExtractionFilters(limit=self._limit.value() or None)
        settings = self.ctx.settings

        def factory(c=creds):
            return make_source(c, settings, scraper_max_pages=5)

        self._worker = ExtractionWorker(factory, self.ctx.database, self._project_id, filters)
        self._worker.progress.connect(lambda d, t, m: self._ext_status.setText(f"{d} محصول — {m}"))
        self._worker.finished_result.connect(self._extract_done)
        self._worker.failed.connect(lambda msg: self._ext_status.setText(msg))
        self._worker.finished.connect(self._worker.deleteLater)
        self._worker.start()

    def _extract_done(self, result) -> None:
        self._ext_progress.setRange(0, 1)
        self._ext_progress.setValue(1)
        self._worker = None
        if result.error:
            self._ext_status.setText(f"خطا: {result.error}")
            return
        self._ext_status.setText(f"✓ {result.total_emitted} محصول استخراج شد.")
        self._set_step(2)

    # ── ایمپورت ─────────────────────────────────────────────────
    def _populate_targets(self) -> None:
        self._target.clear()
        for name in self.ctx.vault.list_names():
            creds = self.ctx.vault.load(name)
            if creds and creds.auth_type in ("woo_api", "woo_target"):
                self._target.addItem(name)
        self._target_hint.setText(
            "" if self._target.count() else "اتصال مقصد ووکامرس بسازید (نوع «ووکامرس مقصد»)."
        )

    def _start_import(self) -> None:
        self._btn_next.setVisible(False)
        creds = self.ctx.vault.load(self._target.currentText())
        if creds is None or self._project_id is None:
            self._imp_status.setText("اتصال مقصد نامعتبر است.")
            return
        options = ImportOptions(image_mode=self._image_mode.currentData(), duplicate_mode="skip")
        settings = self.ctx.settings

        def factory(c=creds, o=options):
            return make_target(c, settings, o)

        self._worker = ImportWorker(factory, self.ctx.database, self._project_id)
        self._worker.progress.connect(lambda d, t, m: self._imp_status.setText(f"{d}/{t or '?'} — {m}"))
        self._worker.finished_result.connect(self._import_done)
        self._worker.failed.connect(lambda msg: self._imp_status.setText(msg))
        self._worker.finished.connect(self._worker.deleteLater)
        self._worker.start()

    def _import_done(self, result) -> None:
        self._imp_progress.setRange(0, 1)
        self._imp_progress.setValue(1)
        self._worker = None
        self._imp_status.setText(
            f"✓ تمام شد — ساخت {result.created}، به‌روزرسانی {result.updated}، "
            f"رد {result.skipped}، ناموفق {result.failed}."
        )
        self._btn_next.setVisible(True)
        self._btn_next.setText("پایان")
        self._btn_next.clicked.disconnect()
        self._btn_next.clicked.connect(self.accept)

    def reject(self) -> None:
        if self._worker is not None:
            try:
                self._worker.cancel()
            except Exception:  # noqa: BLE001
                pass
        super().reject()
