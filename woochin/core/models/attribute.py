"""مدل ویژگی (Attribute) محصول."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class Attribute(BaseModel):
    """ویژگی محصول (مثل «رنگ» یا «سایز»).

    * ``variation``: آیا این ویژگی مبنای تنوع‌هاست؟
    * ``visible``: نمایش در صفحهٔ محصول.
    * ``taxonomy``: برای ویژگی‌های سراسری (global) مقدار دارد، مثل ``pa_color``؛
      برای ویژگی‌های سفارشی (custom) ``None`` است. این تمایز در فاز ۳ (نگاشت) مهم می‌شود.
    """

    model_config = ConfigDict(str_strip_whitespace=True)

    name: str
    options: list[str] = Field(default_factory=list)
    position: int = 0
    visible: bool = True
    variation: bool = False
    source_id: int | None = None
    target_id: int | None = None  # شناسهٔ ویژگی در مقصد (پس از نگاشت در فاز ۴)
    taxonomy: str | None = None

    @property
    def is_global(self) -> bool:
        """ویژگی سراسری است یا سفارشی؟"""
        return bool(self.taxonomy) or bool(self.source_id)

    def key(self) -> str:
        return (self.taxonomy or self.name).strip().lower()
