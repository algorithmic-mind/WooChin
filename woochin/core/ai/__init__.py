"""موتور هوش مصنوعی (اختیاری، مبتنی بر OpenAI) برای بازنویسی محتوای محصول."""

from __future__ import annotations

from .engine import AIEngine, AIError

__all__ = ["AIEngine", "AIError"]
