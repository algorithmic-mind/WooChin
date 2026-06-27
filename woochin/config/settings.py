"""مسیرهای داده و تنظیمات زمان اجرا.

``AppPaths`` مسیرهای وابسته به سیستم‌عامل را محاسبه می‌کند (محل پایگاه‌داده،
لاگ‌ها، کلید رمزنگاری و فایل اعتبارنامه‌ها). ``Settings`` تنظیمات قابل‌تغییر
کاربر را نگه می‌دارد و به‌صورت JSON در پوشهٔ دادهٔ برنامه ذخیره می‌شود.
"""

from __future__ import annotations

import json
import os
import sys
from dataclasses import asdict, dataclass, field
from functools import lru_cache
from pathlib import Path

from . import constants


def _platform_data_root() -> Path:
    """ریشهٔ پوشهٔ دادهٔ کاربر بر اساس سیستم‌عامل."""
    if sys.platform.startswith("win"):
        base = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
    elif sys.platform == "darwin":
        base = str(Path.home() / "Library" / "Application Support")
    else:  # لینوکس و سایر یونیکس‌ها
        base = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(base)


@dataclass(frozen=True)
class AppPaths:
    """مسیرهای استاندارد برنامه. با ``AppPaths.create()`` بسازید."""

    data_dir: Path

    @classmethod
    def create(cls, override: Path | None = None) -> "AppPaths":
        data_dir = Path(override) if override else _platform_data_root() / constants.APP_NAME
        data_dir.mkdir(parents=True, exist_ok=True)
        return cls(data_dir=data_dir)

    @property
    def db_path(self) -> Path:
        return self.data_dir / "woochin.db"

    @property
    def log_dir(self) -> Path:
        d = self.data_dir / "logs"
        d.mkdir(parents=True, exist_ok=True)
        return d

    @property
    def log_file(self) -> Path:
        return self.log_dir / "woochin.log"

    @property
    def key_file(self) -> Path:
        """فایل کلید Fernet (fallback در صورت نبود keyring)."""
        return self.data_dir / "secret.key"

    @property
    def credentials_file(self) -> Path:
        """گاوصندوق اعتبارنامه‌های رمزگذاری‌شده."""
        return self.data_dir / "credentials.enc"

    @property
    def settings_file(self) -> Path:
        return self.data_dir / "settings.json"

    @property
    def media_cache_dir(self) -> Path:
        """محل دانلود موقت تصاویر برای آپلود معکوس (فاز ۴)."""
        d = self.data_dir / "media_cache"
        d.mkdir(parents=True, exist_ok=True)
        return d


@dataclass
class Settings:
    """تنظیمات قابل‌ویرایش کاربر."""

    # شبکه
    http_timeout: float = constants.DEFAULT_TIMEOUT
    max_retries: int = constants.DEFAULT_MAX_RETRIES
    per_page: int = constants.DEFAULT_PER_PAGE
    verify_ssl: bool = True

    # اسکرپینگ
    scrape_delay: float = constants.DEFAULT_SCRAPE_DELAY
    scrape_max_pages: int = constants.DEFAULT_SCRAPE_MAX_PAGES
    user_agent: str = constants.DEFAULT_USER_AGENT

    # ظاهر (در فاز ۲ استفاده می‌شود)
    language: str = "fa"
    theme: str = "light"  # light | dark
    show_welcome: bool = True  # نمایش آلرت خوش‌آمد + هدایت به حالت ساده

    # موتور هوش مصنوعی (OpenAI یا سازگار) — کلید API جداگانه و رمزشده ذخیره می‌شود
    ai_enabled: bool = False
    ai_model: str = "gpt-4o-mini"
    ai_base_url: str = ""  # برای endpointهای سازگار با OpenAI (اختیاری)
    ai_system_prompt: str = (
        "تو یک کارشناس تولید محتوای فروشگاهی فارسی هستی. متن‌ها را روان، جذاب، "
        "بدون اغراق و بهینه برای سئو بنویس. فقط خروجی نهایی را بده."
    )

    def save(self, paths: AppPaths) -> None:
        paths.settings_file.write_text(
            json.dumps(asdict(self), ensure_ascii=False, indent=2), encoding="utf-8"
        )

    @classmethod
    def load(cls, paths: AppPaths) -> "Settings":
        if paths.settings_file.exists():
            try:
                data = json.loads(paths.settings_file.read_text(encoding="utf-8"))
                known = {k: v for k, v in data.items() if k in cls.__dataclass_fields__}
                return cls(**known)
            except (json.JSONDecodeError, TypeError, ValueError):
                # فایل خراب — به پیش‌فرض برگرد
                return cls()
        return cls()


@lru_cache(maxsize=1)
def get_settings(override_dir: str | None = None) -> tuple[AppPaths, Settings]:
    """نمونهٔ یکتا (singleton) از مسیرها و تنظیمات بارگذاری‌شده.

    برای تست می‌توان ``override_dir`` داد تا داده‌ها در پوشهٔ موقت بنشینند.
    """
    paths = AppPaths.create(Path(override_dir) if override_dir else None)
    settings = Settings.load(paths)
    return paths, settings
