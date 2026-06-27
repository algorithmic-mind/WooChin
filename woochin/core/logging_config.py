"""پیکربندی لاگ‌گذاری ساختاریافته با شناسهٔ job.

خروجی هم‌زمان به کنسول و فایل می‌رود. در فاز ۲ یک handler مخصوص Qt اضافه می‌شود
تا لاگ‌ها در پنل UI هم نمایش داده شوند (از طریق پارامتر ``extra_handlers``).
"""

from __future__ import annotations

import logging
import uuid
from logging.handlers import RotatingFileHandler
from pathlib import Path

_LOG_FORMAT = "%(asctime)s [%(levelname)s] [job:%(job_id)s] %(name)s — %(message)s"
_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"
_ROOT_LOGGER = "woochin"


class _JobIdFilter(logging.Filter):
    """تضمین وجود فیلد ``job_id`` در هر رکورد (برای فرمت‌کننده)."""

    def filter(self, record: logging.LogRecord) -> bool:
        if not hasattr(record, "job_id"):
            record.job_id = "-"
        return True


def setup_logging(
    *,
    level: int = logging.INFO,
    log_file: Path | None = None,
    extra_handlers: list[logging.Handler] | None = None,
) -> logging.Logger:
    """راه‌اندازی لاگر ریشهٔ برنامه. ایمن در برابر فراخوانی چندباره."""
    logger = logging.getLogger(_ROOT_LOGGER)
    logger.setLevel(level)
    logger.propagate = False

    # جلوگیری از افزودن handler تکراری
    if getattr(logger, "_woochin_configured", False) and not extra_handlers:
        return logger

    formatter = logging.Formatter(_LOG_FORMAT, datefmt=_DATE_FORMAT)
    job_filter = _JobIdFilter()

    if not getattr(logger, "_woochin_configured", False):
        console = logging.StreamHandler()
        console.setFormatter(formatter)
        console.addFilter(job_filter)
        logger.addHandler(console)

        if log_file is not None:
            file_handler = RotatingFileHandler(
                log_file, maxBytes=2_000_000, backupCount=3, encoding="utf-8"
            )
            file_handler.setFormatter(formatter)
            file_handler.addFilter(job_filter)
            logger.addHandler(file_handler)

        logger._woochin_configured = True  # type: ignore[attr-defined]

    for handler in extra_handlers or []:
        handler.setFormatter(formatter)
        handler.addFilter(job_filter)
        logger.addHandler(handler)

    return logger


def new_job_id() -> str:
    """شناسهٔ کوتاه و یکتا برای ردیابی یک عملیات (استخراج/import)."""
    return uuid.uuid4().hex[:8]


def get_job_logger(name: str, job_id: str) -> logging.LoggerAdapter:
    """لاگری که ``job_id`` را به همهٔ رکوردها تزریق می‌کند."""
    base = logging.getLogger(f"{_ROOT_LOGGER}.{name}" if not name.startswith(_ROOT_LOGGER) else name)
    return logging.LoggerAdapter(base, {"job_id": job_id})
