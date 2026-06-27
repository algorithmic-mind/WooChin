"""پیکربندی سراسری برنامه: ثابت‌ها، مسیرها و تنظیمات زمان اجرا."""

from __future__ import annotations

from . import constants
from .settings import AppPaths, Settings, get_settings

__all__ = ["constants", "AppPaths", "Settings", "get_settings"]
