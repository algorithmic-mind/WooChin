"""موتور نگاشت (فاز ۳): تبدیل محصولات مبدأ بر اساس قوانین کاربر.

این بخش هستهٔ ارزش پروژه است: نگاشت دسته‌ها و ویژگی‌ها به مقصد و اعمال قوانین
تبدیل (پیشوند/پسوند نام، تعدیل قیمت، بازنویسی وضعیت، فیلتر تصاویر).
"""

from __future__ import annotations

from .engine import MappingEngine
from .models import (
    AttributeMapping,
    CategoryMapping,
    MappingAction,
    MappingProfile,
    TransformRules,
)

__all__ = [
    "AttributeMapping",
    "CategoryMapping",
    "MappingAction",
    "MappingEngine",
    "MappingProfile",
    "TransformRules",
]
