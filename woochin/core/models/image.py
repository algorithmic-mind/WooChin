"""مدل تصویر (تصویر شاخص + گالری)."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class Image(BaseModel):
    """یک تصویر محصول.

    ``position`` ترتیب نمایش است؛ تصویر با ``position == 0`` تصویر شاخص محسوب می‌شود.
    ``target_id`` پس از آپلود به مقصد در فاز ۴ پر می‌شود (media_id وردپرس مقصد).
    """

    model_config = ConfigDict(str_strip_whitespace=True)

    src: str
    alt: str = ""
    name: str = ""
    position: int = 0
    source_id: int | None = None
    target_id: int | None = Field(default=None, description="media_id در سایت مقصد")

    def __hash__(self) -> int:  # برای حذف تکراری‌ها بر اساس آدرس
        return hash(self.src)
