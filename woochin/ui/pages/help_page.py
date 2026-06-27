"""صفحهٔ راهنما: نحوهٔ دریافت اعتبارنامه‌های ووکامرس و وردپرس."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QTextBrowser

from .base_page import BasePage, fixed_body

_HELP_HTML = """
<div dir="rtl" style="line-height: 1.9;">

<h2>۱) دریافت کلید REST API ووکامرس (روش ترجیحی)</h2>
<p>برای استخراج با API به یک «Consumer Key» و «Consumer Secret» نیاز دارید:</p>
<ol>
  <li>وارد پیشخوان وردپرس سایت <b>مبدأ</b> شوید.</li>
  <li>به مسیر <b>ووکامرس ← تنظیمات ← پیشرفته ← REST API</b> بروید.</li>
  <li>روی <b>«افزودن کلید» (Add key)</b> کلیک کنید.</li>
  <li>یک «توضیح» مثل <i>WooChin</i> بنویسید، کاربر مدیر را انتخاب کنید و
      سطح دسترسی را روی <b>«خواندن» (Read)</b> بگذارید (برای استخراج کافی است؛
      برای import در مقصد به <b>«خواندن/نوشتن»</b> نیاز دارید).</li>
  <li>روی <b>«ایجاد کلید API»</b> بزنید.</li>
  <li>اکنون <b>Consumer Key</b> (با <code>ck_</code>) و <b>Consumer Secret</b>
      (با <code>cs_</code>) نمایش داده می‌شود. <b>همین‌جا کپی کنید</b>، چون سکرت
      دیگر نمایش داده نمی‌شود.</li>
  <li>این دو مقدار را در صفحهٔ <b>«اتصال‌ها»</b>ی ووچین وارد کنید.</li>
</ol>
<p style="color:#B7791F;"><b>نکته:</b> سایت باید روی <b>HTTPS</b> باشد. اگر تست اتصال
ناموفق بود و سرور هدر Authorization را حذف می‌کند، گزینهٔ
<b>«ارسال کلید/سکرت در کوئری»</b> را فعال کنید.</p>

<hr>

<h2>۲) ساخت Application Password وردپرس (برای آپلود تصویر — فاز ۴)</h2>
<p>برای آپلود واقعی تصاویر به کتابخانهٔ رسانهٔ سایت <b>مقصد</b>:</p>
<ol>
  <li>وارد پیشخوان وردپرس سایت <b>مقصد</b> شوید.</li>
  <li>به <b>کاربران ← پروفایل</b> (Users → Profile) بروید.</li>
  <li>تا بخش <b>«Application Passwords»</b> پایین بروید.</li>
  <li>یک نام مثل <i>WooChin</i> بنویسید و روی <b>«Add New Application Password»</b> بزنید.</li>
  <li>رمز ۲۴ کاراکتری تولیدشده (مثل <code>xxxx xxxx xxxx xxxx</code>) را کپی کنید.</li>
  <li>این رمز را به‌همراه <b>نام کاربری</b> وردپرس در اتصال مقصد وارد کنید.</li>
</ol>
<p style="color:#B7791F;"><b>نکته:</b> اگر بخش Application Passwords را نمی‌بینید،
یعنی سایت روی HTTPS نیست یا افزونه‌ای آن را غیرفعال کرده است.</p>

<hr>

<h2>۳) اگر API در دسترس نیست</h2>
<p>اگر به پیشخوان دسترسی ندارید یا REST API فعال نیست، از روش <b>اسکرپر</b>
استفاده کنید: کافی است نشانی <b>صفحهٔ فروشگاه یا یک دسته</b> را وارد کنید
(مثل <code>https://example.com/shop</code>). ووچین ساختار استاندارد ووکامرس را
تشخیص می‌دهد و محصولات را استخراج می‌کند.</p>

<hr>

<h2>۴) جریان کار پیشنهادی</h2>
<ol>
  <li><b>اتصال‌ها:</b> اعتبارنامهٔ مبدأ (و بعداً مقصد) را بسازید و «تست اتصال» بگیرید.</li>
  <li><b>استخراج:</b> اتصال و فیلترها را انتخاب و استخراج را شروع کنید.</li>
  <li><b>محصولات:</b> نتیجه را ببینید و موارد موردنظر را انتخاب کنید.</li>
  <li><b>نگاشت و ایمپورت:</b> نگاشت دسته/ویژگی و درج در مقصد.</li>
</ol>

<p style="color:#6E56CF;"><b>هر استخراج یک «پروژه» است</b> و در صفحهٔ «پروژه‌ها»
قابل مشاهده و حذف کامل (با همهٔ محصولاتش) است.</p>

</div>
"""


class HelpPage(BasePage):
    def __init__(self, context) -> None:
        super().__init__(context)
        body = fixed_body(self)
        browser = QTextBrowser()
        browser.setOpenExternalLinks(True)
        browser.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        browser.setHtml(_HELP_HTML)
        body.addWidget(browser, 1)
