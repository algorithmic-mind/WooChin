"""بارگذار تصویر ناهمگام برای پیش‌نمایش بندانگشتی محصولات.

دانلود در ``QThreadPool`` انجام می‌شود (خارج از ترد UI). توجه: ``QPixmap`` فقط در
ترد UI ساخته می‌شود؛ بنابراین worker یک ``QImage`` تولید و منتشر می‌کند و تبدیل
به ``QPixmap`` در اسلات ترد UI انجام می‌شود.
"""

from __future__ import annotations

import httpx
from PyQt6.QtCore import QObject, QRunnable, Qt, QThreadPool, pyqtSignal
from PyQt6.QtGui import QImage


class _Emitter(QObject):
    done = pyqtSignal(str, QImage)


class _DownloadTask(QRunnable):
    def __init__(self, url: str, size: int, emitter: _Emitter) -> None:
        super().__init__()
        self._url = url
        self._size = size
        self._emitter = emitter

    def run(self) -> None:
        image = QImage()
        try:
            response = httpx.get(self._url, timeout=10.0, follow_redirects=True)
            if response.is_success:
                image.loadFromData(response.content)
                if not image.isNull():
                    image = image.scaled(
                        self._size,
                        self._size,
                        Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                        Qt.TransformationMode.SmoothTransformation,
                    )
        except Exception:  # noqa: BLE001 - خطای تصویر نباید برنامه را بشکند
            image = QImage()
        self._emitter.done.emit(self._url, image)


class ImageLoader(QObject):
    """درخواست و کش تصاویر بندانگشتی.

    سیگنال ``loaded(url, QImage)`` در ترد UI منتشر می‌شود؛ تصویر ممکن است null
    باشد (یعنی بارگذاری ناموفق → باید placeholder نشان داده شود).
    """

    loaded = pyqtSignal(str, QImage)

    def __init__(self, size: int = 44, max_threads: int = 4) -> None:
        super().__init__()
        self._size = size
        self._pool = QThreadPool()
        self._pool.setMaxThreadCount(max_threads)
        self._emitter = _Emitter()
        self._emitter.done.connect(self._on_done)
        self._cache: dict[str, QImage] = {}
        self._inflight: set[str] = set()

    def request(self, url: str) -> None:
        if not url:
            return
        if url in self._cache:
            self.loaded.emit(url, self._cache[url])
            return
        if url in self._inflight:
            return
        self._inflight.add(url)
        self._pool.start(_DownloadTask(url, self._size, self._emitter))

    def _on_done(self, url: str, image: QImage) -> None:
        self._inflight.discard(url)
        if not image.isNull():
            self._cache[url] = image
        self.loaded.emit(url, image)
