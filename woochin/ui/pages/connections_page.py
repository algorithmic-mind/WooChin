"""صفحهٔ اتصال‌ها: ساخت/ویرایش/تست/ذخیرهٔ اعتبارنامهٔ منبع و مقصد."""

from __future__ import annotations

from PyQt6.QtWidgets import (
    QHBoxLayout,
    QListWidget,
    QMessageBox,
    QWidget,
)

from woochin.ui.factories import make_source
from woochin.ui.widgets.common import (
    card,
    h_row,
    heading,
    icon_button,
    muted_label,
)
from woochin.ui.widgets.credential_form import CredentialForm
from woochin.ui.workers import ConnectionWorker

from .base_page import BasePage, fixed_body


class ConnectionsPage(BasePage):
    def __init__(self, context) -> None:
        super().__init__(context)
        self._worker: ConnectionWorker | None = None

        body = fixed_body(self)
        split = QHBoxLayout()
        split.setSpacing(16)

        # ── ستون راست: فهرست ──
        list_card, list_layout = card()
        list_card.setMaximumWidth(280)
        list_layout.addWidget(heading("اتصال‌های ذخیره‌شده", "H3"))
        self._list = QListWidget()
        self._list.itemSelectionChanged.connect(self._on_select)
        list_layout.addWidget(self._list, 1)
        list_buttons, lb_layout = h_row(8)
        btn_new = icon_button("جدید", "plus", self.ctx.theme)
        btn_new.clicked.connect(self._on_new)
        btn_del = icon_button("حذف", "trash", self.ctx.theme, variant="danger")
        btn_del.clicked.connect(self._on_delete)
        lb_layout.addWidget(btn_new)
        lb_layout.addWidget(btn_del)
        lb_layout.addStretch(1)
        list_layout.addWidget(list_buttons)
        split.addWidget(list_card)

        # ── ستون چپ: فرم ──
        form_card, form_layout = card()
        form_layout.addWidget(heading("جزئیات اتصال", "H3"))
        self._form = CredentialForm()
        form_layout.addWidget(self._form)

        actions, act_layout = h_row(8)
        self._btn_test = icon_button("تست اتصال", "connections", self.ctx.theme)
        self._btn_test.clicked.connect(self._on_test)
        self._btn_save = icon_button("ذخیره", "save", self.ctx.theme, variant="accent")
        self._btn_save.clicked.connect(self._on_save)
        act_layout.addWidget(self._btn_save)
        act_layout.addWidget(self._btn_test)
        act_layout.addStretch(1)
        form_layout.addWidget(actions)

        self._status = muted_label("")
        form_layout.addWidget(self._status)
        form_layout.addStretch(1)
        split.addWidget(form_card, 1)

        body.addLayout(split, 1)
        self._reload_list()

    def on_show(self) -> None:
        self._reload_list()

    # ── فهرست ───────────────────────────────────────────────────
    def _reload_list(self) -> None:
        self._list.clear()
        for name in self.ctx.vault.list_names():
            self._list.addItem(name)

    def _on_select(self) -> None:
        item = self._list.currentItem()
        if item is None:
            return
        creds = self.ctx.vault.load(item.text())
        if creds is not None:
            self._form.set_credentials(creds)
            self._set_status("")

    def _on_new(self) -> None:
        self._list.clearSelection()
        self._form.clear()
        self._set_status("فرم برای اتصال جدید آماده است.")

    def _on_delete(self) -> None:
        item = self._list.currentItem()
        if item is None:
            self.toast("ابتدا یک اتصال را انتخاب کنید.", "error")
            return
        name = item.text()
        reply = QMessageBox.question(self, "حذف اتصال", f"اتصال «{name}» حذف شود؟")
        if reply == QMessageBox.StandardButton.Yes:
            self.ctx.vault.delete(name)
            self._reload_list()
            self._form.clear()
            self.toast("اتصال حذف شد.", "success")

    # ── ذخیره ───────────────────────────────────────────────────
    def _on_save(self) -> None:
        creds = self._form.get_credentials()
        if not creds.name:
            self._set_status("نام اتصال را وارد کنید.", error=True)
            self.toast("نام اتصال را وارد کنید.", "error")
            return
        if not creds.base_url:
            self._set_status("نشانی سایت را وارد کنید.", error=True)
            self.toast("نشانی سایت را وارد کنید.", "error")
            return
        self.ctx.vault.save(creds)
        self._reload_list()
        self._set_status(f"اتصال «{creds.name}» ذخیره شد.", success=True)
        self.toast(f"اتصال «{creds.name}» ذخیره شد.", "success")

    # ── تست اتصال ───────────────────────────────────────────────
    def _on_test(self) -> None:
        creds = self._form.get_credentials()
        if not creds.base_url:
            self._set_status("برای تست، نشانی سایت لازم است.", error=True)
            return
        if creds.auth_type == "wp_app_password":
            QMessageBox.information(
                self,
                "اتصال مقصد",
                "این اتصال برای آپلود تصویر در فاز ۴ استفاده می‌شود و تست آن در آن مرحله انجام می‌شود.",
            )
            return

        self._btn_test.setEnabled(False)
        self._set_status("در حال تست اتصال…")
        settings = self.ctx.settings
        self._worker = ConnectionWorker(lambda c=creds: make_source(c, settings))
        self._worker.finished_result.connect(self._on_test_done)
        self._worker.finished.connect(self._worker.deleteLater)
        self._worker.start()

    def _on_test_done(self, ok: bool, message: str, _details: dict) -> None:
        self._btn_test.setEnabled(True)
        if ok:
            self._set_status(message, success=True)
            self.toast("اتصال موفق بود.", "success")
        else:
            self._set_status(message, error=True)
            self.toast("اتصال ناموفق بود.", "error")
        self._worker = None

    # ── کمکی ────────────────────────────────────────────────────
    def _set_status(self, text: str, *, error: bool = False, success: bool = False) -> None:
        palette = self.ctx.theme.palette
        color = ""
        if error:
            color = f"color:{palette.danger};"
        elif success:
            color = f"color:{palette.success};"
        self._status.setStyleSheet(color)
        self._status.setText(text)
