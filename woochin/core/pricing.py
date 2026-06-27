"""نرمال‌سازی هوشمند قیمت.

قیمت‌ها از منابع مختلف با قالب‌های گوناگون می‌آیند:
* عددِ تمیز API ووکامرس: ``"9000000"`` یا ``"9000000.00"``
* نمایشِ انسانی با جداکنندهٔ هزار: ``"۹٬۰۰۰٬۰۰۰"`` یا ``"9.000.000 تومان"``
* قالب اروپایی: ``"1.234,56"`` (نقطه = هزار، کاما = اعشار)

اگر قیمتِ نقطه‌دارِ هزار (مثل ``90.000.000``) بدون نرمال‌سازی به مقصد فرستاده شود،
ووکامرس مقصد نقطه را اعشار می‌خواند و قیمت به ``90.0`` تبدیل می‌شود. این ماژول
آن را به یک رشتهٔ عددی تمیز (بدون جداکنندهٔ هزار) تبدیل می‌کند.

دو تابع:
* ``normalize_price`` — محافظه‌کار؛ تک‌جداکننده را اعشار فرض می‌کند مگر چند جداکننده
  باشد (مناسب API/مقصد که قیمت تقریباً عددی است).
* ``normalize_display_price`` — تهاجمی؛ گروهِ سه‌رقمی پس از تک‌جداکننده را هزار فرض
  می‌کند (مناسب اسکرپینگِ نمایشِ انسانی).
"""

from __future__ import annotations

import re

_DIGIT_MAP = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")


def _format(value: float) -> str:
    if value == int(value):
        return str(int(value))
    return f"{value:.4f}".rstrip("0").rstrip(".")


def _resolve_single(body: str, sep: str, *, aggressive: bool) -> str:
    parts = body.split(sep)
    if len(parts) > 2:
        # چند جداکننده از یک نوع → همگی جداکنندهٔ هزار
        return "".join(parts)
    left, right = parts
    if right == "":  # جداکنندهٔ انتهایی بی‌معنا: «9000.»
        return left
    if aggressive and len(right) == 3 and left:
        # گروه سه‌رقمی → جداکنندهٔ هزار (مثل «9.000» → 9000)
        return left + right
    return f"{left}.{right}"  # اعشار


def normalize_price(raw: object, *, aggressive_thousands: bool = False) -> str:
    """تبدیل یک قیمتِ خام به رشتهٔ عددیِ تمیز (یا رشتهٔ تهی در صورت نامعتبر)."""
    if raw is None:
        return ""
    text = str(raw).strip().translate(_DIGIT_MAP)
    text = re.sub(r"[^0-9.,\-]", "", text)  # فقط رقم، نقطه، کاما، منفی
    if not text:
        return ""

    negative = text.startswith("-")
    text = text.lstrip("+-")
    if not text:
        return ""

    has_dot = "." in text
    has_comma = "," in text

    if has_dot and has_comma:
        # هر دو هستند: آخرین جداکننده، اعشار است
        if text.rfind(",") > text.rfind("."):
            text = text.replace(".", "").replace(",", ".")  # اروپایی: کاما اعشار
        else:
            text = text.replace(",", "")  # آمریکایی: نقطه اعشار
    elif has_comma:
        text = _resolve_single(text, ",", aggressive=aggressive_thousands)
    elif has_dot:
        text = _resolve_single(text, ".", aggressive=aggressive_thousands)

    try:
        value = float(text)
    except ValueError:
        return ""
    if negative:
        value = -value
    return _format(value)


def normalize_display_price(raw: object) -> str:
    """نرمال‌سازی قیمتِ نمایشی (اسکرپ‌شده) با فرضِ جداکنندهٔ هزارِ سه‌رقمی."""
    return normalize_price(raw, aggressive_thousands=True)
