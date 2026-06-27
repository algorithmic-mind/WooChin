"""ثابت‌های سراسری برنامه (مستقل از وضعیت زمان اجرا)."""

from __future__ import annotations

# ── شناسهٔ برنامه ────────────────────────────────────────────────
APP_NAME = "WooChin"
APP_DISPLAY_NAME = "ووچین"
APP_VERSION = "0.1.0"

# ── مسیرهای REST API ووکامرس / وردپرس ───────────────────────────
WC_API_PATH = "/wp-json/wc/v3"          # ووکامرس
WP_API_PATH = "/wp-json/wp/v2"          # وردپرس (برای آپلود تصاویر در فاز ۴)

# ── صفحه‌بندی ────────────────────────────────────────────────────
DEFAULT_PER_PAGE = 100                   # حداکثر مجاز ووکامرس برای هر صفحه
MAX_PER_PAGE = 100

# ── HTTP ─────────────────────────────────────────────────────────
DEFAULT_TIMEOUT = 30.0                    # ثانیه
DEFAULT_MAX_RETRIES = 3
DEFAULT_BACKOFF_FACTOR = 0.5              # تأخیر = backoff * (2 ** تلاش)
DEFAULT_USER_AGENT = f"{APP_NAME}/{APP_VERSION} (+woochin-migrator)"

# ── ادب اسکرپینگ (جلوگیری از بلاک‌شدن) ──────────────────────────
DEFAULT_SCRAPE_DELAY = 1.0                # ثانیه بین درخواست‌ها
DEFAULT_SCRAPE_MAX_PAGES = 50             # سقف صفحات لیستینگ

# ── keyring ──────────────────────────────────────────────────────
KEYRING_SERVICE = APP_NAME
KEYRING_KEY_USERNAME = "fernet-master-key"

# ── هدرهای رایج پاسخ ووکامرس (برای شمارش کل) ────────────────────
HEADER_TOTAL = "X-WP-Total"
HEADER_TOTAL_PAGES = "X-WP-TotalPages"
