"""وضعیت خالی (Empty State) با هدایت کاربر به گام بعد."""

from __future__ import annotations

from PyQt6.QtCore import QSize, Qt, pyqtSignal
from PyQt6.QtWidgets import QLabel, QVBoxLayout, QWidget

from woochin.ui.theme.icons import make_icon
from woochin.ui.widgets.common import faint_label, heading, make_button, muted_label


class EmptyState(QWidget):
    """نمایش مرکزی هنگام نبودِ داده، همراه دکمهٔ اقدام اختیاری."""

    action_clicked = pyqtSignal()

    def __init__(
        self,
        icon_name: str,
        title: str,
        body: str,
        *,
        action_text: str | None = None,
        theme=None,
    ) -> None:
        super().__init__()
        self._icon_name = icon_name

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(10)

        self._icon = QLabel()
        self._icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._icon, alignment=Qt.AlignmentFlag.AlignCenter)

        title_label = heading(title, "EmptyTitle")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title_label)

        body_label = muted_label(body)
        body_label.setObjectName("EmptyBody")
        body_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        body_label.setMaximumWidth(420)
        layout.addWidget(body_label, alignment=Qt.AlignmentFlag.AlignCenter)

        if action_text:
            self._button = make_button(action_text, variant="accent")
            self._button.clicked.connect(self.action_clicked.emit)
            layout.addSpacing(4)
            layout.addWidget(self._button, alignment=Qt.AlignmentFlag.AlignCenter)

        if theme is not None:
            theme.register(self._refresh_icon)

    def _refresh_icon(self, palette) -> None:
        self._icon.setPixmap(make_icon(self._icon_name, palette.text_faint, 52).pixmap(QSize(52, 52)))
