# WooChin — ابزار مهاجرت محصولات ووکامرس

نرم‌افزار دسکتاپ (PyQt6) برای **استخراج** محصولات از یک سایت ووکامرس، **نگاشت**
فیلدها/دسته‌ها/ویژگی‌ها، و **import معکوس** به یک سایت ووکامرس مقصد.

> این پروژه فازبندی‌شده ساخته شد. **هر چهار فاز کامل و قابل‌آزمایش‌اند.**

---

## وضعیت فازها

| فاز | عنوان | وضعیت |
|-----|-------|-------|
| ۱ | استخراج (API + Scraper)، مدل یکپارچه، ذخیره‌سازی، امنیت | ✅ کامل |
| ۲ | رابط کاربری PyQt6 (RTL، فونت وزیر، تم روشن/تاریک، سایدبار + نوار بالا) | ✅ کامل |
| ۳ | موتور نگاشت دسته/ویژگی/فیلد + پروفایل قابل‌ذخیره + پیش‌نمایش زنده | ✅ کامل |
| ۴ | import معکوس + آپلود تصویر (واقعی/sideload) + صف با resume | ✅ کامل |

علاوه بر این، یک **حالت ساده (ویزارد گام‌به‌گام)** هم هست که در ۴ گام محصولات را
استخراج و به مقصد آپلود می‌کند (دکمهٔ «حالت ساده» در نوار بالا یا آلرت خوش‌آمد ابتدای اجرا).

---

## نصب

نیازمندی: **Python 3.11+** (توسعه روی 3.14).

```bash
# ۱) ساخت محیط مجازی (توصیه‌شده)
python -m venv .venv
# ویندوز:
.venv\Scripts\activate
# لینوکس/مک:
source .venv/bin/activate

# ۲) نصب وابستگی‌ها
pip install -r requirements.txt
```

> اگر نصب `lxml` روی سیستم شما با خطا مواجه شد، نگران نباشید؛ اسکرپر به‌صورت
> خودکار به پارسر داخلی پایتون (`html.parser`) سقوط می‌کند.

---

## اجرای برنامه (رابط گرافیکی)

```bash
python -m woochin
```

رابط کاربری **راست‌چین**، با فونت **وزیر** (وزیرمتن، همراه پروژه در
`woochin/ui/resources/fonts/`)، آیکن‌های برداری SVG، **نوار بالا** و **سایدبار
بخش‌بندی‌شده**، و تم **روشن/تاریک** (قابل تعویض از نوار بالا).

جریان کار در سایدبار به‌ترتیب گام‌ها چیده شده است:

1. **اتصال‌ها** — اعتبارنامهٔ مبدأ/مقصد + «تست اتصال»
2. **استخراج** — انتخاب اتصال، فیلترها، پیشرفت زنده و امکان لغو
3. **محصولات** — جدول با چک‌باکس انتخاب، جست‌وجو و پیش‌نمایش تصویر
4. **نگاشت** — نگاشت دسته/ویژگی، قوانین تبدیل و **پیش‌نمایش زندهٔ** قبل/بعد
5. **ایمپورت** — انتخاب مقصد، حالت تصویر (آپلود واقعی/sideload)، مدیریت تکراری
   (skip/update/create) و صف با **resume** (ادامه پس از قطع)

و بخش **مدیریت**: **پروژه‌ها** (فهرست و حذف کامل) · **لاگ‌ها** (زنده + export) ·
**راهنما** (آموزش گام‌به‌گام دریافت API).

برای import به یک اتصال از نوع **«ووکامرس مقصد»** نیاز دارید که هم کلید/سکرت
ووکامرس (با دسترسی نوشتن) و هم نام‌کاربری + Application Password وردپرس (برای
آپلود واقعی تصویر) را در خود دارد.

> تمام عملیات شبکه‌ای در `QThread` اجرا می‌شود تا UI هرگز فریز نشود.

---

## آزمایش فاز ۱ (خط فرمان)

### ۱) دموی آفلاین (بدون نیاز به سایت واقعی)
کل خط لوله را با دادهٔ نمونه اجرا می‌کند: نرمال‌سازی → کش در SQLite → نمایش.

```bash
python -m woochin.cli demo
```

### ۲) فهرست و مدیریت پروژه‌ها
هر استخراج یک **پروژه** است؛ قابل فهرست‌شدن و حذف کامل (با همهٔ محصولاتش).

```bash
python -m woochin.cli projects          # فهرست پروژه‌ها
python -m woochin.cli show 1            # نمایش محصولات پروژهٔ ۱
python -m woochin.cli delete 1         # حذف کامل پروژهٔ ۱
```

### ۳) تست اتصال به یک سایت واقعی
```bash
# REST API
python -m woochin.cli test-connection --source api \
    --url https://your-shop.com --key ck_xxx --secret cs_xxx

# اسکرپر
python -m woochin.cli test-connection --source scraper \
    --url https://your-shop.com/shop
```

### ۴) استخراج واقعی
```bash
# از API با فیلتر تعداد
python -m woochin.cli extract --source api \
    --url https://your-shop.com --key ck_xxx --secret cs_xxx --limit 50

# از اسکرپر با فیلتر قیمت
python -m woochin.cli extract --source scraper \
    --url https://your-shop.com/shop --max-pages 3 --min-price 100000
```

اگر سرور هدر `Authorization` را حذف می‌کند، گزینهٔ `--query-auth` را اضافه کنید.

---

## ساخت خروجی اجرایی (ویندوز/لینوکس/مک)

PyInstaller امکان cross-compile ندارد؛ اسکریپت را روی **همان سیستم‌عاملِ هدف** اجرا کنید.

```bash
pip install -r requirements-build.txt

# (اختیاری) بازتولید آیکن‌ها از app_icon.svg
python tools/make_icons.py

# ساخت خروجی برای سیستم‌عامل فعلی
python tools/build.py            # پوشه‌ای (پایدارتر)
python tools/build.py --onefile  # تک‌فایل
```

خروجی در پوشهٔ `dist/` ساخته می‌شود. آیکن برنامه (`woochin/ui/resources/app_icon.*`)
به‌صورت خودکار برای هر سیستم‌عامل انتخاب می‌شود (ico/icns/png).

---

## اجرای تست‌ها

```bash
pip install pytest
pytest   # ۴۴ تست (روی محیط بدون نمایشگر:  QT_QPA_PLATFORM=offscreen pytest)
```

تست‌ها شامل نرمالایزر، لایهٔ ذخیره‌سازی (با حذف آبشاری)، فیلترها و رمزنگاری
اعتبارنامه‌ها هستند و کاملاً آفلاین (با دادهٔ mock) اجرا می‌شوند.

---

## معماری

```
woochin/
├── core/                  # منطق مستقل از UI (بدون وابستگی به PyQt)
│   ├── models/            # مدل‌های pydantic: Product, Variation, Category, ...
│   ├── connectors/
│   │   ├── source/        # ApiSource, ScraperSource, normalizer, fetcher
│   │   └── target/        # WooApiTarget, MediaUploader (آپلود تصویر) — فاز ۴
│   ├── mapping/           # MappingEngine, MappingProfile, قوانین تبدیل (فاز ۳)
│   ├── pipeline/          # ExtractionPipeline + ImportPipeline (صف با resume)
│   ├── storage/           # SQLAlchemy: Database, مدل‌های ORM, repositoryها
│   ├── security/          # CredentialManager, CredentialVault (Fernet)
│   └── logging_config.py  # لاگ ساختاریافته با job-id
├── ui/                    # رابط کاربری PyQt6 (به core وابسته، نه برعکس)
│   ├── windows/           # MainWindow (سایدبار + نوار بالا + QStackedWidget)
│   ├── pages/             # Projects, Connections, Extract, Products, Mapping, Logs, Help, …
│   ├── widgets/           # Sidebar, Topbar, Toast, EmptyState, ProductTable, …
│   ├── workers/           # QThread: ConnectionWorker, ExtractionWorker
│   ├── theme/             # ThemeManager + QSS + آیکن‌های SVG (تم روشن/تاریک)
│   ├── resources/fonts/   # فونت وزیرمتن
│   ├── context.py         # AppContext (Database, Vault, Settings, LogBridge)
│   └── app.py             # راه‌اندازی QApplication
├── config/                # ثابت‌ها، مسیرها و تنظیمات
├── samples.py             # دادهٔ نمونه برای دمو
├── cli.py                 # نقطهٔ ورود فاز ۱ (خط فرمان)
└── main.py                # نقطهٔ ورود رابط گرافیکی
```

**اصل کلیدی:** لایهٔ `core` هیچ‌گاه PyQt را import نمی‌کند. ارتباط با UI از طریق
callbackها و رویدادها انجام می‌شود.

### محل ذخیرهٔ داده‌ها
| داده | مسیر (ویندوز) |
|------|----------------|
| پایگاه‌داده | `%APPDATA%\WooChin\woochin.db` |
| لاگ‌ها | `%APPDATA%\WooChin\logs\` |
| کلید رمزنگاری | `keyring` سیستم (یا `%APPDATA%\WooChin\secret.key`) |
| اعتبارنامه‌ها | `%APPDATA%\WooChin\credentials.enc` (رمزگذاری‌شده) |

---

## نکات امنیتی
- اعتبارنامه‌ها هرگز به‌صورت plain-text ذخیره نمی‌شوند (رمزنگاری Fernet).
- کلید رمزنگاری ترجیحاً در keyring سیستم‌عامل نگه‌داری می‌شود.
- فایل‌های `*.db`، `*.key` و `*.enc` در `.gitignore` قرار دارند.
