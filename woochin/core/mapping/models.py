"""مدل‌های نگاشت (pydantic v2)."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class MappingAction(str, Enum):
    """رفتار نگاشت برای یک دسته یا ویژگی."""

    MAP = "map"        # اتصال به مورد موجود در مقصد
    CREATE = "create"  # ساخت در مقصد (با همان نام یا نام جدید)
    SKIP = "skip"      # نادیده‌گرفتن (حذف از خروجی)


class CategoryMapping(BaseModel):
    """نگاشت یک دستهٔ مبدأ به مقصد."""

    model_config = ConfigDict(str_strip_whitespace=True)

    source_key: str
    source_name: str = ""
    action: MappingAction = MappingAction.CREATE
    target_name: str = ""
    target_id: int | None = None


class AttributeMapping(BaseModel):
    """نگاشت یک ویژگی مبدأ به مقصد."""

    model_config = ConfigDict(str_strip_whitespace=True)

    source_key: str
    source_name: str = ""
    action: MappingAction = MappingAction.CREATE
    target_name: str = ""
    target_id: int | None = None


class TransformRules(BaseModel):
    """قوانین تبدیل سراسری روی هر محصول.

    توجه: عمداً ``str_strip_whitespace`` ندارد تا فاصله‌های معنادارِ پیشوند/پسوند
    (مثل «[نو] ») حفظ شوند.
    """

    name_prefix: str = ""
    name_suffix: str = ""
    sku_prefix: str = ""
    price_adjust_percent: float = 0.0          # درصد تغییر قیمت (مثبت/منفی)
    price_round: int | None = None             # گردکردن به نزدیک‌ترین مضرب (مثلاً ۱۰۰۰)
    status_override: str | None = None         # بازنویسی وضعیت (publish/draft/…)
    drop_images: bool = False                  # حذف همهٔ تصاویر
    skip_first_image: bool = False             # حذف تصویر شاخص (مثلاً واترمارک)


class MappingProfile(BaseModel):
    """پروفایل کامل نگاشت که قابل ذخیره و استفادهٔ مجدد است."""

    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = "پروفایل پیش‌فرض"
    categories: list[CategoryMapping] = Field(default_factory=list)
    attributes: list[AttributeMapping] = Field(default_factory=list)
    rules: TransformRules = Field(default_factory=TransformRules)

    def category_for(self, key: str) -> CategoryMapping | None:
        for mapping in self.categories:
            if mapping.source_key == key:
                return mapping
        return None

    def attribute_for(self, key: str) -> AttributeMapping | None:
        for mapping in self.attributes:
            if mapping.source_key == key:
                return mapping
        return None
