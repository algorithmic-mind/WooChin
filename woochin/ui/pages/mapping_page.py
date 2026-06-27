"""صفحهٔ نگاشت (فاز ۳): نگاشت دسته/ویژگی + قوانین تبدیل + پیش‌نمایش زنده."""

from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QHeaderView,
    QLineEdit,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QTextBrowser,
)

from woochin.core.mapping import (
    AttributeMapping,
    CategoryMapping,
    MappingAction,
    MappingEngine,
    MappingProfile,
    TransformRules,
)
from woochin.core.storage import (
    MappingProfileRepository,
    ProductRepository,
    ProjectRepository,
    row_to_product,
)
from woochin.ui.widgets.common import card, form_layout, h_row, heading, icon_button, muted_label

from .base_page import BasePage, scroll_body

_ACTIONS = [("ساخت در مقصد", "create"), ("نگاشت به موجود", "map"), ("نادیده‌گرفتن", "skip")]
_STATUSES = [
    ("بدون تغییر", ""),
    ("منتشر", "publish"),
    ("پیش‌نویس", "draft"),
    ("در انتظار", "pending"),
    ("خصوصی", "private"),
]


class MappingPage(BasePage):
    navigate_to = pyqtSignal(str)

    def __init__(self, context) -> None:
        super().__init__(context)
        self._project_ids: list[int] = []
        self._cat_rows: list[tuple] = []
        self._attr_rows: list[tuple] = []

        body = scroll_body(self)
        body.addWidget(self._build_top())
        body.addWidget(self._build_category_card())
        body.addWidget(self._build_attribute_card())
        body.addWidget(self._build_rules_card())
        body.addWidget(self._build_preview_card())
        body.addStretch(1)

    # ── نوار بالا: پروژه و پروفایل ──────────────────────────────
    def _build_top(self):
        frame, layout = card()
        row, row_layout = h_row(10)
        row_layout.addWidget(muted_label("پروژهٔ مبدأ:"))
        self._project = QComboBox()
        self._project.setMinimumWidth(220)
        self._project.currentIndexChanged.connect(self._on_project_changed)
        row_layout.addWidget(self._project)

        row_layout.addWidget(muted_label("پروفایل:"))
        self._profile = QComboBox()
        self._profile.setMinimumWidth(170)
        row_layout.addWidget(self._profile)
        btn_load = icon_button("بارگذاری", "refresh", self.ctx.theme)
        btn_load.clicked.connect(self._on_load)
        row_layout.addWidget(btn_load)
        row_layout.addStretch(1)
        layout.addWidget(row)

        name_row, name_layout = h_row(10)
        name_layout.addWidget(muted_label("نام پروفایل:"))
        self._profile_name = QLineEdit()
        self._profile_name.setPlaceholderText("پروفایل پیش‌فرض")
        self._profile_name.setMaximumWidth(260)
        name_layout.addWidget(self._profile_name)
        btn_save = icon_button("ذخیرهٔ پروفایل", "save", self.ctx.theme, variant="accent")
        btn_save.clicked.connect(self._on_save)
        name_layout.addWidget(btn_save)
        name_layout.addStretch(1)
        btn_to_import = icon_button("ادامه به ایمپورت", "import", self.ctx.theme, variant="ghost")
        btn_to_import.clicked.connect(lambda: self.navigate_to.emit("import"))
        name_layout.addWidget(btn_to_import)
        layout.addWidget(name_row)

        self._hint = muted_label("")
        layout.addWidget(self._hint)
        return frame

    # ── جدول نگاشت دسته‌ها ──────────────────────────────────────
    def _build_category_card(self):
        frame, layout = card()
        layout.addWidget(heading("نگاشت دسته‌بندی", "H3"))
        layout.addWidget(muted_label("هر دستهٔ مبدأ را به مقصد متصل یا برای ساخت علامت‌گذاری کنید."))
        self._cat_table = self._make_mapping_table("دستهٔ مبدأ")
        layout.addWidget(self._cat_table)
        return frame

    def _build_attribute_card(self):
        frame, layout = card()
        layout.addWidget(heading("نگاشت ویژگی‌ها", "H3"))
        layout.addWidget(muted_label("تطبیق ویژگی‌های مبدأ با مقصد (سراسری یا سفارشی)."))
        self._attr_table = self._make_mapping_table("ویژگی مبدأ")
        layout.addWidget(self._attr_table)
        return frame

    def _make_mapping_table(self, first_header: str) -> QTableWidget:
        table = QTableWidget(0, 3)
        table.setHorizontalHeaderLabels([first_header, "عملیات", "نام در مقصد"])
        table.verticalHeader().setVisible(False)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setShowGrid(False)
        table.setMinimumHeight(150)
        table.setMaximumHeight(230)
        table.verticalHeader().setDefaultSectionSize(46)
        header = table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        table.setColumnWidth(1, 150)
        return table

    # ── کارت قوانین تبدیل ───────────────────────────────────────
    def _build_rules_card(self):
        frame, layout = card()
        layout.addWidget(heading("قوانین تبدیل", "H3"))
        form = form_layout(10)

        self._name_prefix = QLineEdit()
        self._name_prefix.setPlaceholderText("مثلاً: [نو] ")
        form.addRow("پیشوند نام", self._name_prefix)
        self._name_suffix = QLineEdit()
        form.addRow("پسوند نام", self._name_suffix)
        self._sku_prefix = QLineEdit()
        form.addRow("پیشوند SKU", self._sku_prefix)

        self._price_pct = QDoubleSpinBox()
        self._price_pct.setRange(-90.0, 1000.0)
        self._price_pct.setSuffix("  ٪")
        form.addRow("تغییر قیمت", self._price_pct)

        self._price_round = QSpinBox()
        self._price_round.setRange(0, 10_000_000)
        self._price_round.setSingleStep(1000)
        self._price_round.setSpecialValueText("بدون گردکردن")
        form.addRow("گردکردن قیمت به مضرب", self._price_round)

        self._status = QComboBox()
        for label, value in _STATUSES:
            self._status.addItem(label, value)
        form.addRow("بازنویسی وضعیت", self._status)

        self._drop_images = QCheckBox("حذف همهٔ تصاویر")
        form.addRow("", self._drop_images)
        self._skip_first = QCheckBox("حذف تصویر شاخص (مثلاً واترمارک)")
        form.addRow("", self._skip_first)

        layout.addLayout(form)
        return frame

    # ── کارت پیش‌نمایش ──────────────────────────────────────────
    def _build_preview_card(self):
        frame, layout = card()
        top, top_layout = h_row(8)
        top_layout.addWidget(heading("پیش‌نمایش زنده", "H3"))
        top_layout.addStretch(1)
        btn = icon_button("به‌روزرسانی پیش‌نمایش", "play", self.ctx.theme)
        btn.clicked.connect(self._on_preview)
        top_layout.addWidget(btn)
        layout.addWidget(top)

        self._preview = QTextBrowser()
        self._preview.setMinimumHeight(150)
        self._preview.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        layout.addWidget(self._preview)
        return frame

    # ── چرخهٔ حیات ──────────────────────────────────────────────
    def on_show(self) -> None:
        self._reload_projects()
        self._reload_profiles()

    def _reload_projects(self) -> None:
        selected = self._current_project_id()
        self._project.blockSignals(True)
        self._project.clear()
        self._project_ids = []
        with self.ctx.database.session() as session:
            for project in ProjectRepository(session).list():
                self._project.addItem(f"{project.name}  (#{project.id})", project.id)
                self._project_ids.append(project.id)
        if selected in self._project_ids:
            self._project.setCurrentIndex(self._project_ids.index(selected))
        self._project.blockSignals(False)
        if self._project_ids:
            self._on_project_changed()
        else:
            self._hint.setText("هنوز پروژه‌ای برای نگاشت نیست — ابتدا یک استخراج انجام دهید.")

    def _reload_profiles(self) -> None:
        self._profile.clear()
        with self.ctx.database.session() as session:
            for name in MappingProfileRepository(session).list_names():
                self._profile.addItem(name)

    def _current_project_id(self) -> int | None:
        data = self._project.currentData()
        return int(data) if data is not None else None

    def _on_project_changed(self) -> None:
        pid = self._current_project_id()
        if pid is None:
            return
        cats: dict[str, str] = {}
        attrs: dict[str, str] = {}
        with self.ctx.database.session() as session:
            for row in ProductRepository(session).list_rows(pid):
                product = row_to_product(row)
                for category in product.categories:
                    cats.setdefault(category.key(), category.name)
                for attribute in product.attributes:
                    attrs.setdefault(attribute.key(), attribute.name)
        self._populate_table(self._cat_table, self._cat_rows, cats)
        self._populate_table(self._attr_table, self._attr_rows, attrs)
        self._hint.setText(
            f"{len(cats)} دستهٔ یکتا و {len(attrs)} ویژگی در این پروژه یافت شد."
        )

    def _populate_table(self, table: QTableWidget, store: list, data: dict[str, str]) -> None:
        table.setRowCount(0)
        store.clear()
        for key, name in sorted(data.items(), key=lambda kv: kv[1]):
            r = table.rowCount()
            table.insertRow(r)
            item = QTableWidgetItem(name)
            item.setData(Qt.ItemDataRole.UserRole, key)
            table.setItem(r, 0, item)
            combo = QComboBox()
            for label, value in _ACTIONS:
                combo.addItem(label, value)
            table.setCellWidget(r, 1, combo)
            target = QLineEdit()
            target.setPlaceholderText("نام در مقصد (اختیاری)")
            table.setCellWidget(r, 2, target)
            store.append((key, name, combo, target))

    # ── جمع‌آوری و اعمال پروفایل ────────────────────────────────
    def _collect_profile(self) -> MappingProfile:
        categories = [
            CategoryMapping(
                source_key=key,
                source_name=name,
                action=MappingAction(combo.currentData()),
                target_name=target.text().strip(),
            )
            for key, name, combo, target in self._cat_rows
        ]
        attributes = [
            AttributeMapping(
                source_key=key,
                source_name=name,
                action=MappingAction(combo.currentData()),
                target_name=target.text().strip(),
            )
            for key, name, combo, target in self._attr_rows
        ]
        rules = TransformRules(
            name_prefix=self._name_prefix.text(),
            name_suffix=self._name_suffix.text(),
            sku_prefix=self._sku_prefix.text(),
            price_adjust_percent=self._price_pct.value(),
            price_round=self._price_round.value() or None,
            status_override=self._status.currentData() or None,
            drop_images=self._drop_images.isChecked(),
            skip_first_image=self._skip_first.isChecked(),
        )
        return MappingProfile(
            name=self._profile_name.text().strip() or "پروفایل پیش‌فرض",
            categories=categories,
            attributes=attributes,
            rules=rules,
        )

    def _apply_profile_to_ui(self, profile: MappingProfile) -> None:
        self._profile_name.setText(profile.name)
        rules = profile.rules
        self._name_prefix.setText(rules.name_prefix)
        self._name_suffix.setText(rules.name_suffix)
        self._sku_prefix.setText(rules.sku_prefix)
        self._price_pct.setValue(rules.price_adjust_percent)
        self._price_round.setValue(rules.price_round or 0)
        idx = self._status.findData(rules.status_override or "")
        self._status.setCurrentIndex(idx if idx >= 0 else 0)
        self._drop_images.setChecked(rules.drop_images)
        self._skip_first.setChecked(rules.skip_first_image)

        self._apply_mappings(self._cat_rows, {m.source_key: m for m in profile.categories})
        self._apply_mappings(self._attr_rows, {m.source_key: m for m in profile.attributes})

    @staticmethod
    def _apply_mappings(store: list, index: dict) -> None:
        for key, _name, combo, target in store:
            mapping = index.get(key)
            if mapping is None:
                continue
            pos = combo.findData(mapping.action.value)
            if pos >= 0:
                combo.setCurrentIndex(pos)
            target.setText(mapping.target_name)

    # ── اقدامات ─────────────────────────────────────────────────
    def _on_save(self) -> None:
        profile = self._collect_profile()
        with self.ctx.database.session() as session:
            MappingProfileRepository(session).save(profile)
        self._reload_profiles()
        self._profile.setCurrentText(profile.name)
        self.toast(f"پروفایل «{profile.name}» ذخیره شد.", "success")

    def _on_load(self) -> None:
        name = self._profile.currentText()
        if not name:
            self.toast("پروفایلی برای بارگذاری نیست.", "error")
            return
        with self.ctx.database.session() as session:
            profile = MappingProfileRepository(session).load(name)
        if profile is None:
            self.toast("بارگذاری پروفایل ناموفق بود.", "error")
            return
        self._apply_profile_to_ui(profile)
        self.toast(f"پروفایل «{name}» بارگذاری شد.", "success")

    def _on_preview(self) -> None:
        pid = self._current_project_id()
        if pid is None:
            self.toast("ابتدا یک پروژه انتخاب کنید.", "error")
            return
        with self.ctx.database.session() as session:
            rows = ProductRepository(session).list_rows(pid, limit=1)
        if not rows:
            self.toast("این پروژه محصولی ندارد.", "error")
            return
        before = row_to_product(rows[0])
        after = MappingEngine(self._collect_profile()).apply(before)
        self._preview.setHtml(self._format_preview(before, after))

    @staticmethod
    def _format_preview(before, after) -> str:
        def line(product) -> str:
            cats = "، ".join(c.name for c in product.categories) or "—"
            return (
                f"<b>{product.name}</b><br>"
                f"قیمت عادی: {product.regular_price or '—'} | "
                f"وضعیت: {product.status.value} | "
                f"دسته‌ها: {cats} | "
                f"تصاویر: {len(product.images)}"
            )

        return (
            '<div dir="rtl" style="line-height:1.9;">'
            f'<div style="color:#888;">— قبل —</div>{line(before)}'
            "<hr>"
            f'<div style="color:#6E56CF;">— بعد —</div>{line(after)}'
            "</div>"
        )
