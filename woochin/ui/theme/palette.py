"""پالت‌های رنگی پالایش‌شدهٔ تم روشن و تاریک."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Palette:
    """توکن‌های رنگی یک تم."""

    name: str
    # سطوح
    bg: str
    surface: str
    surface_hover: str
    surface_sunken: str
    border: str
    border_strong: str
    # متن
    text: str
    text_muted: str
    text_faint: str
    # تأکیدی
    accent: str
    accent_hover: str
    accent_soft: str
    accent_text: str
    # وضعیت‌ها
    success: str
    success_soft: str
    warning: str
    warning_soft: str
    danger: str
    danger_soft: str
    # سایدبار و نوار بالا
    sidebar_bg: str
    sidebar_text: str
    sidebar_muted: str
    sidebar_active_bg: str
    sidebar_active_text: str
    topbar_bg: str

    @property
    def is_dark(self) -> bool:
        return self.name == "dark"


LIGHT = Palette(
    name="light",
    bg="#F1F2F8",
    surface="#FFFFFF",
    surface_hover="#F5F6FC",
    surface_sunken="#ECEEF6",
    border="#E5E7F1",
    border_strong="#D2D6E5",
    text="#1E2230",
    text_muted="#646980",
    text_faint="#9398AD",
    accent="#6E56CF",
    accent_hover="#5D45BE",
    accent_soft="#EEEAFB",
    accent_text="#FFFFFF",
    success="#2E9E6B",
    success_soft="#E5F6EE",
    warning="#B7791F",
    warning_soft="#FBF1DC",
    danger="#DC3A52",
    danger_soft="#FBE7EB",
    sidebar_bg="#FFFFFF",
    sidebar_text="#4C5165",
    sidebar_muted="#969BB0",
    sidebar_active_bg="#EEEAFB",
    sidebar_active_text="#6E56CF",
    topbar_bg="#F1F2F8",
)

DARK = Palette(
    name="dark",
    bg="#131419",
    surface="#1C1E27",
    surface_hover="#242734",
    surface_sunken="#181A22",
    border="#2A2D3A",
    border_strong="#3A3E4F",
    text="#E9EAF2",
    text_muted="#9DA2B5",
    text_faint="#6E7385",
    accent="#8B7AE0",
    accent_hover="#9D8DE8",
    accent_soft="#272337",
    accent_text="#15121F",
    success="#36C088",
    success_soft="#17291F",
    warning="#E0A93B",
    warning_soft="#2A2417",
    danger="#F2667C",
    danger_soft="#2C1A1E",
    sidebar_bg="#1C1E27",
    sidebar_text="#B9BDCC",
    sidebar_muted="#6E7385",
    sidebar_active_bg="#272337",
    sidebar_active_text="#B9A9F2",
    topbar_bg="#14151B",
)

PALETTES = {LIGHT.name: LIGHT, DARK.name: DARK}
