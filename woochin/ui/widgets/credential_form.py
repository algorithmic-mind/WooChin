"""فرم ورود/ویرایش اعتبارنامهٔ منبع یا مقصد."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QLineEdit,
    QWidget,
)

from woochin.core.security import Credentials

# (مقدار، برچسب فارسی)
_ROLES = [("source", "منبع (مبدأ استخراج)"), ("target", "مقصد (import)")]
_AUTH_TYPES = [
    ("woo_api", "ووکامرس REST API (مبدأ)"),
    ("scraper", "اسکرپر (بدون API)"),
    ("woo_target", "ووکامرس مقصد (محصول + تصویر)"),
    ("wp_app_password", "وردپرس Application Password"),
]


class CredentialForm(QWidget):
    """فرم اعتبارنامه که فیلدهایش بر اساس نوع احراز هویت تغییر می‌کند."""

    def __init__(self) -> None:
        super().__init__()
        layout = QFormLayout(self)
        layout.setSpacing(10)
        layout.setLabelAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        layout.setFormAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
        layout.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)

        self.name = QLineEdit()
        self.name.setPlaceholderText("مثلاً: فروشگاه اصلی")

        self.role = QComboBox()
        for value, label in _ROLES:
            self.role.addItem(label, value)

        self.auth_type = QComboBox()
        for value, label in _AUTH_TYPES:
            self.auth_type.addItem(label, value)
        self.auth_type.currentIndexChanged.connect(self._update_visibility)

        self.base_url = QLineEdit()
        self.base_url.setPlaceholderText("https://example.com")

        self.consumer_key = QLineEdit()
        self.consumer_key.setPlaceholderText("ck_…")
        self.consumer_secret = QLineEdit()
        self.consumer_secret.setPlaceholderText("cs_…")
        self.consumer_secret.setEchoMode(QLineEdit.EchoMode.Password)

        self.wp_username = QLineEdit()
        self.wp_username.setPlaceholderText("نام کاربری وردپرس")
        self.wp_app_password = QLineEdit()
        self.wp_app_password.setPlaceholderText("xxxx xxxx xxxx xxxx")
        self.wp_app_password.setEchoMode(QLineEdit.EchoMode.Password)

        self.query_string_auth = QCheckBox("ارسال کلید/سکرت در کوئری (اگر سرور هدر Authorization را حذف می‌کند)")
        self.verify_ssl = QCheckBox("بررسی گواهی SSL")
        self.verify_ssl.setChecked(True)
        self.show_secret = QCheckBox("نمایش کلیدهای محرمانه")
        self.show_secret.toggled.connect(self._toggle_secret_echo)

        # برچسب‌ها را برای نمایش/مخفی‌سازی نگه می‌داریم
        self._rows: dict[str, tuple] = {}
        self._add_row(layout, "name", "نام اتصال", self.name)
        self._add_row(layout, "role", "نقش", self.role)
        self._add_row(layout, "auth_type", "نوع اتصال", self.auth_type)
        self._add_row(layout, "base_url", "نشانی سایت", self.base_url)
        self._add_row(layout, "consumer_key", "Consumer Key", self.consumer_key)
        self._add_row(layout, "consumer_secret", "Consumer Secret", self.consumer_secret)
        self._add_row(layout, "wp_username", "نام کاربری وردپرس", self.wp_username)
        self._add_row(layout, "wp_app_password", "Application Password", self.wp_app_password)
        self._add_row(layout, "query_string_auth", "", self.query_string_auth)
        self._add_row(layout, "verify_ssl", "", self.verify_ssl)
        self._add_row(layout, "show_secret", "", self.show_secret)

        self._update_visibility()

    def _add_row(self, layout: QFormLayout, key: str, label: str, widget: QWidget) -> None:
        if label:
            layout.addRow(label, widget)
            self._rows[key] = (layout.labelForField(widget), widget)
        else:
            layout.addRow(widget)
            self._rows[key] = (None, widget)

    def _set_row_visible(self, key: str, visible: bool) -> None:
        label, widget = self._rows[key]
        widget.setVisible(visible)
        if label is not None:
            label.setVisible(visible)

    def _update_visibility(self) -> None:
        auth = self.auth_type.currentData()
        is_api = auth == "woo_api"
        is_wp = auth == "wp_app_password"
        is_scraper = auth == "scraper"
        is_target = auth == "woo_target"

        self._set_row_visible("consumer_key", is_api or is_target)
        self._set_row_visible("consumer_secret", is_api or is_target)
        self._set_row_visible("query_string_auth", is_api or is_target)
        self._set_row_visible("wp_username", is_wp or is_target)
        self._set_row_visible("wp_app_password", is_wp or is_target)
        self._set_row_visible("show_secret", is_api or is_wp or is_target)

        if is_scraper:
            self.base_url.setPlaceholderText("https://example.com/shop  (صفحهٔ فروشگاه یا دسته)")
        else:
            self.base_url.setPlaceholderText("https://example.com")

    def _toggle_secret_echo(self, show: bool) -> None:
        mode = QLineEdit.EchoMode.Normal if show else QLineEdit.EchoMode.Password
        self.consumer_secret.setEchoMode(mode)
        self.wp_app_password.setEchoMode(mode)

    # ── API عمومی ───────────────────────────────────────────────
    def set_credentials(self, creds: Credentials) -> None:
        self.name.setText(creds.name)
        self._select_data(self.role, creds.role)
        self._select_data(self.auth_type, creds.auth_type)
        self.base_url.setText(creds.base_url)
        self.consumer_key.setText(creds.consumer_key)
        self.consumer_secret.setText(creds.consumer_secret)
        self.wp_username.setText(creds.wp_username)
        self.wp_app_password.setText(creds.wp_app_password)
        self.query_string_auth.setChecked(creds.query_string_auth)
        self.verify_ssl.setChecked(creds.verify_ssl)
        self._update_visibility()

    def get_credentials(self) -> Credentials:
        return Credentials(
            name=self.name.text().strip(),
            role=self.role.currentData(),
            auth_type=self.auth_type.currentData(),
            base_url=self.base_url.text().strip(),
            consumer_key=self.consumer_key.text().strip(),
            consumer_secret=self.consumer_secret.text().strip(),
            wp_username=self.wp_username.text().strip(),
            wp_app_password=self.wp_app_password.text().strip(),
            query_string_auth=self.query_string_auth.isChecked(),
            verify_ssl=self.verify_ssl.isChecked(),
        )

    def clear(self) -> None:
        for field in (
            self.name,
            self.base_url,
            self.consumer_key,
            self.consumer_secret,
            self.wp_username,
            self.wp_app_password,
        ):
            field.clear()
        self.role.setCurrentIndex(0)
        self.auth_type.setCurrentIndex(0)
        self.query_string_auth.setChecked(False)
        self.verify_ssl.setChecked(True)
        self._update_visibility()

    @staticmethod
    def _select_data(combo: QComboBox, value: str) -> None:
        index = combo.findData(value)
        if index >= 0:
            combo.setCurrentIndex(index)
