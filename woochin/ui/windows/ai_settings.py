"""دیالوگ تنظیمات موتور هوش مصنوعی (OpenAI یا سازگار)."""

from __future__ import annotations

from PyQt6.QtWidgets import (
    QCheckBox,
    QDialog,
    QHBoxLayout,
    QLineEdit,
    QPlainTextEdit,
    QVBoxLayout,
)

from woochin.core.ai import AIEngine
from woochin.ui.widgets.common import form_layout, heading, icon_button, make_button, muted_label


class AISettingsDialog(QDialog):
    def __init__(self, ctx, parent=None) -> None:
        super().__init__(parent)
        self.ctx = ctx
        self.setWindowTitle("تنظیمات هوش مصنوعی")
        self.setMinimumWidth(520)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 18, 20, 16)
        outer.setSpacing(12)
        outer.addWidget(heading("موتور هوش مصنوعی", "H2"))
        outer.addWidget(
            muted_label("با فعال‌سازی، می‌توانید توضیحات و عنوان هر محصول را تکی با هوش مصنوعی بازنویسی کنید.")
        )

        if not AIEngine.library_available():
            warn = muted_label("کتابخانهٔ openai نصب نیست. برای استفاده: pip install openai")
            warn.setStyleSheet(f"color:{ctx.theme.palette.warning};")
            outer.addWidget(warn)

        form = form_layout(10)
        self._enabled = QCheckBox("موتور هوش مصنوعی فعال باشد")
        self._enabled.setChecked(ctx.settings.ai_enabled)
        form.addRow("", self._enabled)

        self._api_key = QLineEdit(ctx.vault.get_secret("openai_api_key"))
        self._api_key.setEchoMode(QLineEdit.EchoMode.Password)
        self._api_key.setPlaceholderText("sk-…")
        form.addRow("کلید API", self._api_key)

        self._show_key = QCheckBox("نمایش کلید")
        self._show_key.toggled.connect(
            lambda s: self._api_key.setEchoMode(
                QLineEdit.EchoMode.Normal if s else QLineEdit.EchoMode.Password
            )
        )
        form.addRow("", self._show_key)

        self._model = QLineEdit(ctx.settings.ai_model)
        self._model.setPlaceholderText("gpt-4o-mini")
        form.addRow("مدل", self._model)

        self._base_url = QLineEdit(ctx.settings.ai_base_url)
        self._base_url.setPlaceholderText("اختیاری — برای سرویس‌های سازگار با OpenAI")
        form.addRow("Base URL", self._base_url)

        self._prompt = QPlainTextEdit(ctx.settings.ai_system_prompt)
        self._prompt.setFixedHeight(90)
        form.addRow("دستور سیستمی", self._prompt)
        outer.addLayout(form)

        buttons = QHBoxLayout()
        save = icon_button("ذخیره", "save", ctx.theme, variant="accent")
        save.clicked.connect(self._on_save)
        close = make_button("بستن")
        close.clicked.connect(self.reject)
        buttons.addWidget(save)
        buttons.addWidget(close)
        buttons.addStretch(1)
        outer.addLayout(buttons)

    def _on_save(self) -> None:
        self.ctx.settings.ai_enabled = self._enabled.isChecked()
        self.ctx.settings.ai_model = self._model.text().strip() or "gpt-4o-mini"
        self.ctx.settings.ai_base_url = self._base_url.text().strip()
        self.ctx.settings.ai_system_prompt = self._prompt.toPlainText().strip()
        self.ctx.save_settings()
        self.ctx.vault.set_secret("openai_api_key", self._api_key.text().strip())
        manager = getattr(self.ctx, "toast", None)
        if manager is not None:
            manager.show("تنظیمات هوش مصنوعی ذخیره شد.", kind="success")
        self.accept()
