"""تولید آیکن‌های برنامه (PNG/ICO/ICNS) از ``app_icon.svg``.

اجرا::

    python tools/make_icons.py
"""

from __future__ import annotations

import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:  # noqa: BLE001
    pass

from pathlib import Path

from PyQt6.QtCore import QByteArray, Qt
from PyQt6.QtGui import QImage, QPainter
from PyQt6.QtSvg import QSvgRenderer
from PyQt6.QtWidgets import QApplication

RES = Path(__file__).resolve().parent.parent / "woochin" / "ui" / "resources"
SVG = RES / "app_icon.svg"


def render_png(size: int) -> QImage:
    renderer = QSvgRenderer(QByteArray(SVG.read_bytes()))
    image = QImage(size, size, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    renderer.render(painter)
    painter.end()
    return image


def main() -> int:
    QApplication.instance() or QApplication([])

    render_png(256).save(str(RES / "app_icon.png"))
    print("✓ app_icon.png")

    try:
        from PIL import Image
    except ImportError:
        print("Pillow نصب نیست — ICO/ICNS رد شد (PNG کافی است برای اجرا).")
        return 0

    # ICO چندسایزی برای ویندوز
    base = Image.open(RES / "app_icon.png")
    base.save(RES / "app_icon.ico", sizes=[(s, s) for s in (16, 32, 48, 64, 128, 256)])
    print("✓ app_icon.ico")

    # ICNS برای مک
    try:
        big_path = RES / "_icon_512.png"
        render_png(512).save(str(big_path))
        Image.open(big_path).save(RES / "app_icon.icns")
        big_path.unlink()
        print("✓ app_icon.icns")
    except Exception as exc:  # noqa: BLE001
        print(f"ICNS رد شد: {exc}")

    print("DONE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
