"""پنجرهٔ جزئیات/ویرایش محصول.

نمایش کامل دادهٔ استخراج‌شده (دسته، ویژگی، تنوع، تصویر) و امکان **ویرایش** نام و
توضیحات — به‌صورت دستی یا با **بازنویسی هوش مصنوعی** (در صورت فعال‌بودن موتور AI).
"""

from __future__ import annotations

from PyQt6.QtCore import QSize, Qt
from PyQt6.QtGui import QImage, QPixmap
from PyQt6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from woochin.core.ai import AIEngine
from woochin.core.models import Product
from woochin.core.storage import ProductRepository
from woochin.ui.widgets.common import (
    card,
    h_row,
    heading,
    icon_button,
    make_button,
    muted_label,
)
from woochin.ui.widgets.image_loader import ImageLoader

_TYPE_FA = {"simple": "ساده", "variable": "متنوع", "grouped": "گروهی", "external": "خارجی"}
_STATUS_FA = {"publish": "منتشر", "draft": "پیش‌نویس", "pending": "در انتظار", "private": "خصوصی"}
_STOCK_FA = {"instock": "موجود", "outofstock": "ناموجود", "onbackorder": "پیش‌خرید"}


class ProductDetailDialog(QDialog):
    def __init__(self, product: Product, item_id: int | None = None, ctx=None, parent=None) -> None:
        super().__init__(parent)
        self._product = product
        self._item_id = item_id
        self.ctx = ctx
        self._ai_enabled = bool(
            ctx is not None and getattr(ctx, "settings", None) is not None
            and ctx.settings.ai_enabled and AIEngine.library_available()
        )
        self._ai_worker = None
        self._loader = ImageLoader(size=72)
        self._loader.loaded.connect(self._on_image)
        self._thumbs: dict[str, list[QLabel]] = {}

        self.setWindowTitle("جزئیات و ویرایش محصول")
        self.setMinimumSize(600, 680)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(18, 16, 18, 14)
        outer.setSpacing(10)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        content = QWidget()
        body = QVBoxLayout(content)
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(12)

        body.addWidget(self._content_card(product))
        body.addWidget(self._general_card(product))
        body.addWidget(self._taxonomy_card(product))
        body.addWidget(self._attributes_card(product))
        if product.variations:
            body.addWidget(self._variations_card(product))
        body.addWidget(self._images_card(product))
        body.addStretch(1)
        scroll.setWidget(content)
        outer.addWidget(scroll, 1)

        self._status = muted_label("")
        outer.addWidget(self._status)

        footer = QHBoxLayout()
        if self.ctx is not None and self._item_id is not None:
            save = icon_button("ذخیرهٔ تغییرات", "save", self.ctx.theme, variant="accent")
            save.clicked.connect(self._on_save)
            footer.addWidget(save)
        close = make_button("بستن")
        close.clicked.connect(self.reject)
        footer.addWidget(close)
        footer.addStretch(1)
        outer.addLayout(footer)

    # ── محتوای قابل‌ویرایش ───────────────────────────────────────
    def _content_card(self, p: Product) -> QFrame:
        frame, layout = card()
        layout.addWidget(heading("محتوا (قابل ویرایش)", "H3"))

        layout.addWidget(muted_label("نام محصول:"))
        self._name_edit = QLineEdit(p.name)
        layout.addWidget(self._name_edit)

        if self._ai_enabled:
            self._ai_instruction = QLineEdit()
            self._ai_instruction.setPlaceholderText("دستور دلخواه به هوش مصنوعی (اختیاری) — مثلاً: لحن رسمی و سئوشده")
            layout.addWidget(self._ai_instruction)
        elif self.ctx is not None:
            hint = muted_label("برای بازنویسی با هوش مصنوعی، آن را از «تنظیمات» (چرخ‌دنده) فعال کنید.")
            layout.addWidget(hint)

        layout.addWidget(self._field_header("توضیح کوتاه:", self._rewrite_short))
        self._short_edit = QPlainTextEdit(p.short_description)
        self._short_edit.setFixedHeight(80)
        layout.addWidget(self._short_edit)

        layout.addWidget(self._field_header("توضیحات کامل:", self._rewrite_full))
        self._full_edit = QPlainTextEdit(p.description)
        self._full_edit.setMinimumHeight(150)
        layout.addWidget(self._full_edit)
        return frame

    def _field_header(self, label: str, rewrite_slot) -> QWidget:
        row, lay = h_row(8)
        lay.addWidget(muted_label(label))
        lay.addStretch(1)
        if self._ai_enabled:
            btn = icon_button("بازنویسی با هوش مصنوعی", "play", self.ctx.theme, variant="ghost")
            btn.clicked.connect(rewrite_slot)
            lay.addWidget(btn)
        return row

    # ── کارت‌های فقط‌خواندنی ─────────────────────────────────────
    def _kv(self, layout: QVBoxLayout, label: str, value: str) -> None:
        row, lay = h_row(8)
        lay.addWidget(muted_label(label + ":"))
        val = QLabel(value or "—")
        val.setWordWrap(True)
        lay.addWidget(val, 1)
        layout.addWidget(row)

    def _general_card(self, p: Product) -> QFrame:
        frame, layout = card()
        layout.addWidget(heading("اطلاعات کلی", "H3"))
        self._kv(layout, "SKU", p.sku)
        self._kv(layout, "نوع", _TYPE_FA.get(p.type.value, p.type.value))
        self._kv(layout, "وضعیت", _STATUS_FA.get(p.status.value, p.status.value))
        self._kv(layout, "قیمت", f"{p.regular_price or '—'}  (حراج: {p.sale_price or '—'})")
        self._kv(layout, "موجودی", _STOCK_FA.get(p.stock_status.value, "—"))
        return frame

    def _taxonomy_card(self, p: Product) -> QFrame:
        frame, layout = card()
        layout.addWidget(heading("دسته‌بندی و برچسب", "H3"))
        self._kv(layout, "دسته‌ها", "، ".join(c.name for c in p.categories) or "—")
        self._kv(layout, "برچسب‌ها", "، ".join(t.name for t in p.tags) or "—")
        return frame

    def _attributes_card(self, p: Product) -> QFrame:
        frame, layout = card()
        layout.addWidget(heading("ویژگی‌ها", "H3"))
        if not p.attributes:
            layout.addWidget(muted_label("ویژگی‌ای استخراج نشد."))
        for attr in p.attributes:
            self._kv(layout, attr.name, "، ".join(attr.options) or "—")
        return frame

    def _variations_card(self, p: Product) -> QFrame:
        frame, layout = card()
        layout.addWidget(heading(f"تنوع‌ها ({len(p.variations)})", "H3"))
        for var in p.variations[:30]:
            combo = "، ".join(f"{k}: {v}" for k, v in var.attributes.items())
            price = var.sale_price or var.regular_price or "—"
            self._kv(layout, combo or var.sku or "تنوع", f"قیمت {price}")
        return frame

    def _images_card(self, p: Product) -> QFrame:
        frame, layout = card()
        layout.addWidget(heading(f"تصاویر ({len(p.images)})", "H3"))
        if not p.images:
            layout.addWidget(muted_label("تصویری استخراج نشد."))
            return frame
        strip, lay = h_row(8)
        for image in sorted(p.images, key=lambda i: i.position)[:8]:
            thumb = QLabel("📷")
            thumb.setFixedSize(74, 74)
            thumb.setAlignment(Qt.AlignmentFlag.AlignCenter)
            thumb.setStyleSheet("border:1px solid rgba(128,128,128,0.3); border-radius:8px;")
            lay.addWidget(thumb)
            self._thumbs.setdefault(image.src, []).append(thumb)
            self._loader.request(image.src)
        lay.addStretch(1)
        layout.addWidget(strip)
        return frame

    # ── بازنویسی با هوش مصنوعی ──────────────────────────────────
    def _rewrite_short(self) -> None:
        self._run_ai(self._short_edit, short=True)

    def _rewrite_full(self) -> None:
        self._run_ai(self._full_edit, short=False)

    def _run_ai(self, target: QPlainTextEdit, *, short: bool) -> None:
        from woochin.ui.factories import make_ai_engine
        from woochin.ui.workers import AIWorker

        name = self._name_edit.text().strip()
        current = target.toPlainText()
        instruction = self._ai_instruction.text().strip() if hasattr(self, "_ai_instruction") else ""
        settings, vault = self.ctx.settings, self.ctx.vault

        def task() -> str:
            return make_ai_engine(settings, vault).rewrite_description(
                name, current, instruction, short=short
            )

        self._status.setText("در حال تولید متن با هوش مصنوعی…")
        self._ai_worker = AIWorker(task)
        self._ai_worker.finished_result.connect(lambda text: self._on_ai_done(target, text))
        self._ai_worker.failed.connect(self._on_ai_failed)
        self._ai_worker.finished.connect(self._ai_worker.deleteLater)
        self._ai_worker.start()

    def _on_ai_done(self, target: QPlainTextEdit, text: str) -> None:
        if text:
            target.setPlainText(text)
        self._status.setText("متن با هوش مصنوعی به‌روزرسانی شد.")
        self._ai_worker = None

    def _on_ai_failed(self, message: str) -> None:
        self._status.setText(message)
        self._toast(message, "error")
        self._ai_worker = None

    # ── ذخیره ───────────────────────────────────────────────────
    def _on_save(self) -> None:
        updated = self._product.model_copy(deep=True)
        updated.name = self._name_edit.text().strip() or updated.name
        updated.short_description = self._short_edit.toPlainText()
        updated.description = self._full_edit.toPlainText()
        with self.ctx.database.session() as session:
            ProductRepository(session).update_product(self._item_id, updated)
        self._toast("تغییرات محصول ذخیره شد.", "success")
        self.accept()

    # ── کمکی ────────────────────────────────────────────────────
    def _toast(self, message: str, kind: str) -> None:
        manager = getattr(self.ctx, "toast", None) if self.ctx else None
        if manager is not None:
            manager.show(message, kind=kind)

    def _on_image(self, url: str, image: QImage) -> None:
        if image.isNull():
            return
        pixmap = QPixmap.fromImage(image)
        for label in self._thumbs.get(url, []):
            label.setText("")
            label.setPixmap(pixmap)
