"""تست رمزنگاری و گاوصندوق اعتبارنامه‌ها."""

from __future__ import annotations

import pytest

from woochin.config.settings import AppPaths
from woochin.core.security import Credentials, CredentialManager, CredentialVault


@pytest.fixture
def file_backed_paths(tmp_path, monkeypatch):
    """اجبار به استفاده از فایل کلید (نه keyring سیستم) برای تست هرمتیک."""

    def _raise(*_args, **_kwargs):
        raise RuntimeError("keyring در تست غیرفعال است")

    monkeypatch.setattr("keyring.get_password", _raise, raising=False)
    monkeypatch.setattr("keyring.set_password", _raise, raising=False)
    return AppPaths.create(tmp_path)


def test_encrypt_decrypt_roundtrip(file_backed_paths):
    manager = CredentialManager(file_backed_paths)
    secret = "cs_super_secret_value_123456"

    token = manager.encrypt(secret)
    assert token != secret
    assert manager.decrypt(token) == secret


def test_key_file_created_when_keyring_unavailable(file_backed_paths):
    CredentialManager(file_backed_paths)
    assert file_backed_paths.key_file.exists()


def test_vault_save_load_delete(file_backed_paths):
    vault = CredentialVault(paths=file_backed_paths)
    creds = Credentials(
        name="منبع اصلی",
        role="source",
        base_url="https://shop.example",
        consumer_key="ck_abcdef",
        consumer_secret="cs_super_secret_value_123456",
    )
    vault.save(creds)

    assert "منبع اصلی" in vault.list_names()

    loaded = vault.load("منبع اصلی")
    assert loaded is not None
    assert loaded.consumer_secret == "cs_super_secret_value_123456"

    assert vault.delete("منبع اصلی") is True
    assert vault.load("منبع اصلی") is None


def test_named_secret_roundtrip_and_encrypted(file_backed_paths):
    vault = CredentialVault(paths=file_backed_paths)
    vault.set_secret("openai_api_key", "sk-secret-12345")
    assert vault.get_secret("openai_api_key") == "sk-secret-12345"

    raw = (file_backed_paths.data_dir / "secrets.enc").read_text(encoding="utf-8")
    assert "sk-secret-12345" not in raw  # روی دیسک رمزشده است

    vault.set_secret("openai_api_key", "")  # حذف
    assert vault.get_secret("openai_api_key") == ""


def test_secret_is_not_stored_in_plaintext(file_backed_paths):
    vault = CredentialVault(paths=file_backed_paths)
    creds = Credentials(
        name="t",
        consumer_secret="cs_super_secret_value_123456",
    )
    vault.save(creds)

    content = file_backed_paths.credentials_file.read_text(encoding="utf-8")
    assert "cs_super_secret_value_123456" not in content
