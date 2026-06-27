"""لایهٔ هستهٔ WooChin — کاملاً مستقل از UI.

قاعدهٔ مطلق: هیچ ماژولی در ``woochin.core`` نباید ``PyQt6`` را import کند.
ارتباط با رابط کاربری فقط از طریق callbackها، رویدادها و مدل‌های داده انجام می‌شود.
"""

from __future__ import annotations
