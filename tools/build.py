"""ساخت خروجی اجرایی برای ویندوز/لینوکس/مک با PyInstaller.

PyInstaller امکان cross-compile ندارد؛ این اسکریپت را روی **همان سیستم‌عاملِ هدف**
اجرا کنید (روی ویندوز برای .exe، روی مک برای .app، روی لینوکس برای باینری).

اجرا::

    pip install -r requirements-build.txt
    python tools/build.py            # ساخت onedir (پیش‌فرض، پایدارتر)
    python tools/build.py --onefile  # ساخت تک‌فایل
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "woochin" / "ui" / "resources"
SEP = ";" if os.name == "nt" else ":"


def _data(src: Path, dst: str) -> str:
    return f"{src}{SEP}{dst}"


def _platform_icon() -> Path | None:
    if sys.platform.startswith("win"):
        candidate = RES / "app_icon.ico"
    elif sys.platform == "darwin":
        candidate = RES / "app_icon.icns"
    else:
        candidate = RES / "app_icon.png"
    return candidate if candidate.exists() else None


def main() -> int:
    onefile = "--onefile" in sys.argv

    if not (RES / "app_icon.png").exists():
        print("آیکن یافت نشد؛ ابتدا «python tools/make_icons.py» را اجرا کنید.")

    args: list[str] = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm", "--clean", "--windowed",
        "--name", "WooChin",
        "--paths", str(ROOT),
        "--add-data", _data(RES / "fonts", "woochin/ui/resources/fonts"),
        "--add-data", _data(RES / "app_icon.png", "woochin/ui/resources"),
        "--add-data", _data(RES / "app_icon.svg", "woochin/ui/resources"),
        "--hidden-import", "PyQt6.QtSvg",
        "--collect-submodules", "keyring",
    ]
    if onefile:
        args.append("--onefile")

    icon = _platform_icon()
    if icon is not None:
        args += ["--icon", str(icon)]

    args.append(str(ROOT / "woochin" / "__main__.py"))

    print("اجرای PyInstaller:\n  " + " ".join(args) + "\n")
    result = subprocess.call(args, cwd=str(ROOT))
    if result == 0:
        print("\n✅ ساخت کامل شد. خروجی در پوشهٔ dist/ است.")
    else:
        print("\n❌ ساخت ناموفق بود (کد %s)." % result)
    return result


if __name__ == "__main__":
    sys.exit(main())
