"""پنل لاگ زنده با فیلتر سطح و امکان export."""

from __future__ import annotations

from PyQt6.QtWidgets import QComboBox, QFileDialog, QTextEdit

from woochin.ui.widgets.common import h_row, icon_button

from .base_page import BasePage, fixed_body

_LEVEL_ORDER = {"DEBUG": 0, "INFO": 1, "WARNING": 2, "ERROR": 3, "CRITICAL": 4}


class LogsPage(BasePage):
    def __init__(self, context) -> None:
        super().__init__(context)
        self._entries: list[tuple[str, str, str]] = []

        body = fixed_body(self)

        toolbar, tb_layout = h_row(8)
        self._level = QComboBox()
        self._level.addItem("همه سطوح", "DEBUG")
        self._level.addItem("INFO و بالاتر", "INFO")
        self._level.addItem("هشدار و بالاتر", "WARNING")
        self._level.addItem("فقط خطاها", "ERROR")
        self._level.setCurrentIndex(1)
        self._level.currentIndexChanged.connect(self._refilter)
        tb_layout.addWidget(self._level)
        tb_layout.addStretch(1)
        btn_export = icon_button("ذخیره در فایل", "save", self.ctx.theme)
        btn_export.clicked.connect(self._export)
        btn_clear = icon_button("پاک‌کردن", "trash", self.ctx.theme)
        btn_clear.clicked.connect(self._clear)
        tb_layout.addWidget(btn_export)
        tb_layout.addWidget(btn_clear)
        body.addWidget(toolbar)

        self._view = QTextEdit()
        self._view.setReadOnly(True)
        self._view.setLineWrapMode(QTextEdit.LineWrapMode.NoWrap)
        body.addWidget(self._view, 1)

        self.ctx.log_bridge.record.connect(self._on_record)

    def _colors(self) -> dict[str, str]:
        palette = self.ctx.theme.palette
        return {"WARNING": palette.warning, "ERROR": palette.danger, "CRITICAL": palette.danger}

    def _on_record(self, level: str, name: str, message: str) -> None:
        self._entries.append((level, name, message))
        if len(self._entries) > 5000:
            self._entries = self._entries[-3000:]
            self._refilter()
            return
        if self._passes(level):
            self._append(level, message)

    def _passes(self, level: str) -> bool:
        threshold = self._level.currentData()
        return _LEVEL_ORDER.get(level, 1) >= _LEVEL_ORDER.get(threshold, 0)

    def _append(self, level: str, message: str) -> None:
        color = self._colors().get(level)
        safe = message.replace("<", "&lt;").replace(">", "&gt;")
        if color:
            self._view.append(f'<div style="color:{color};">[{level}] {safe}</div>')
        else:
            self._view.append(f"<div>[{level}] {safe}</div>")

    def _refilter(self) -> None:
        self._view.clear()
        for level, _name, message in self._entries:
            if self._passes(level):
                self._append(level, message)

    def _clear(self) -> None:
        self._entries.clear()
        self._view.clear()

    def _export(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "ذخیرهٔ لاگ", "woochin-log.txt", "Text (*.txt)")
        if not path:
            return
        lines = [f"[{level}] {name}: {message}" for level, name, message in self._entries]
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("\n".join(lines))
        self.toast("لاگ ذخیره شد.", "success")
