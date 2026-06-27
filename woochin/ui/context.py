"""شیء زمینهٔ مشترک برنامه که به همهٔ صفحات تزریق می‌شود.

با گذراندن ``AppContext`` به صفحات، از وابستگی سراسری پرهیز می‌کنیم و تست UI
با یک زمینهٔ ساختگی (پایگاه‌دادهٔ در حافظه) ممکن می‌شود.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from woochin.config import get_settings
from woochin.config.settings import AppPaths, Settings
from woochin.core.security import CredentialVault
from woochin.core.storage import Database

from .logging_bridge import QtLogBridge

if TYPE_CHECKING:
    from .theme import ThemeManager


@dataclass
class AppContext:
    """منابع مشترک سطح برنامه."""

    paths: AppPaths
    settings: Settings
    database: Database
    vault: CredentialVault
    log_bridge: QtLogBridge
    # توسط MainWindow پس از ساخت تنظیم می‌شوند
    theme: "ThemeManager | None" = None
    toast: object | None = None

    @classmethod
    def create(cls) -> "AppContext":
        """ساخت زمینهٔ واقعی روی پایگاه‌دادهٔ پوشهٔ دادهٔ کاربر."""
        paths, settings = get_settings()
        database = Database.from_path(paths.db_path)
        vault = CredentialVault(paths=paths)
        return cls(
            paths=paths,
            settings=settings,
            database=database,
            vault=vault,
            log_bridge=QtLogBridge(),
        )

    def save_settings(self) -> None:
        self.settings.save(self.paths)
