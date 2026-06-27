"""مدیریت تم و ظاهر (QSS، تم روشن/تاریک، فونت وزیر، آیکن‌های SVG)."""

from __future__ import annotations

from .icons import make_icon
from .palette import DARK, LIGHT, PALETTES, Palette
from .theme import ThemeManager, build_qss

__all__ = ["DARK", "LIGHT", "PALETTES", "Palette", "ThemeManager", "build_qss", "make_icon"]
