"""رمزنگاری و نگه‌داری امن اعتبارنامه‌ها.

* ``CredentialManager`` کلید Fernet را مدیریت می‌کند: ابتدا از ``keyring`` سیستم‌عامل
  می‌خواند؛ در صورت نبود، به یک فایل کلید با دسترسی محدود سقوط می‌کند.
* ``CredentialVault`` مجموعه‌اعتبارنامه‌های نام‌گذاری‌شده را به‌صورت **رمزگذاری‌شده**
  در یک فایل ذخیره می‌کند. نام‌ها قابل‌مشاهده‌اند اما کلید/سکرت‌ها رمز شده‌اند.

قاعدهٔ امنیتی: هیچ اعتبارنامه‌ای هرگز به‌صورت plain-text روی دیسک نوشته نمی‌شود.
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken
from pydantic import BaseModel, Field

from woochin.config import constants
from woochin.config.settings import AppPaths

_log = logging.getLogger("woochin.security")


class Credentials(BaseModel):
    """یک مجموعه اعتبارنامه برای منبع یا مقصد."""

    name: str
    role: str = "source"  # source | target
    base_url: str = ""
    auth_type: str = "woo_api"  # woo_api | wp_app_password | scraper

    # ووکامرس REST
    consumer_key: str = ""
    consumer_secret: str = ""
    query_string_auth: bool = False

    # وردپرس (آپلود تصویر، فاز ۴)
    wp_username: str = ""
    wp_app_password: str = ""

    verify_ssl: bool = True
    extra: dict[str, str] = Field(default_factory=dict)


class CredentialManager:
    """مدیریت کلید رمزنگاری و عملیات encrypt/decrypt."""

    def __init__(self, paths: AppPaths | None = None) -> None:
        if paths is None:
            from woochin.config import get_settings

            paths, _ = get_settings()
        self._paths = paths
        self._fernet = Fernet(self._load_or_create_key())

    def _load_or_create_key(self) -> bytes:
        # ۱) تلاش برای keyring سیستم‌عامل (امن‌ترین)
        try:
            import keyring

            existing = keyring.get_password(
                constants.KEYRING_SERVICE, constants.KEYRING_KEY_USERNAME
            )
            if existing:
                return existing.encode("ascii")
            key = Fernet.generate_key()
            keyring.set_password(
                constants.KEYRING_SERVICE, constants.KEYRING_KEY_USERNAME, key.decode("ascii")
            )
            _log.debug("کلید رمزنگاری در keyring ساخته شد.")
            return key
        except Exception as exc:  # noqa: BLE001 - نبود backend برای keyring
            _log.warning("keyring در دسترس نیست؛ از فایل کلید استفاده می‌شود: %s", exc)

        # ۲) fallback به فایل کلید با دسترسی محدود
        return self._load_or_create_key_file()

    def _load_or_create_key_file(self) -> bytes:
        key_file: Path = self._paths.key_file
        if key_file.exists():
            return key_file.read_bytes()
        key = Fernet.generate_key()
        key_file.write_bytes(key)
        try:  # محدودکردن دسترسی (روی ویندوز اثر محدود دارد ولی بی‌ضرر است)
            os.chmod(key_file, 0o600)
        except OSError:
            pass
        return key

    def encrypt(self, plaintext: str) -> str:
        return self._fernet.encrypt(plaintext.encode("utf-8")).decode("ascii")

    def decrypt(self, token: str) -> str:
        try:
            return self._fernet.decrypt(token.encode("ascii")).decode("utf-8")
        except InvalidToken as exc:
            raise ValueError("رمزگشایی ناموفق بود؛ کلید رمزنگاری تغییر کرده است.") from exc


class CredentialVault:
    """گاوصندوق اعتبارنامه‌های نام‌گذاری‌شده (رمزگذاری‌شده روی دیسک)."""

    def __init__(
        self, manager: CredentialManager | None = None, paths: AppPaths | None = None
    ) -> None:
        if paths is None:
            from woochin.config import get_settings

            paths, _ = get_settings()
        self._paths = paths
        self._manager = manager or CredentialManager(paths)

    def _read_index(self) -> dict[str, str]:
        path = self._paths.credentials_file
        if not path.exists():
            return {}
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            _log.warning("فایل اعتبارنامه‌ها خوانده نشد؛ خالی فرض شد.")
            return {}

    def _write_index(self, index: dict[str, str]) -> None:
        self._paths.credentials_file.write_text(
            json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def list_names(self) -> list[str]:
        return sorted(self._read_index().keys())

    def save(self, creds: Credentials) -> None:
        index = self._read_index()
        token = self._manager.encrypt(creds.model_dump_json())
        index[creds.name] = token
        self._write_index(index)
        _log.info("اعتبارنامهٔ «%s» ذخیره شد.", creds.name)

    def load(self, name: str) -> Credentials | None:
        token = self._read_index().get(name)
        if token is None:
            return None
        plaintext = self._manager.decrypt(token)
        return Credentials.model_validate_json(plaintext)

    def delete(self, name: str) -> bool:
        index = self._read_index()
        if name not in index:
            return False
        del index[name]
        self._write_index(index)
        return True

    # ── اسرار عمومی (مثل کلید API هوش مصنوعی) ───────────────────
    def _secrets_path(self) -> Path:
        return self._paths.data_dir / "secrets.enc"

    def set_secret(self, key: str, value: str) -> None:
        """ذخیرهٔ یک سرّ نام‌گذاری‌شده به‌صورت رمزشده (مقدار تهی → حذف)."""
        path = self._secrets_path()
        data: dict[str, str] = {}
        if path.exists():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                data = {}
        if value:
            data[key] = self._manager.encrypt(value)
        else:
            data.pop(key, None)
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def get_secret(self, key: str) -> str:
        path = self._secrets_path()
        if not path.exists():
            return ""
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return ""
        token = data.get(key)
        if not token:
            return ""
        try:
            return self._manager.decrypt(token)
        except ValueError:
            return ""
