"""موتور هوش مصنوعی برای بازنویسی توضیحات و فیلدهای محصول.

از کتابخانهٔ ``openai`` استفاده می‌کند که **اختیاری** است (lazy import). با تنظیم
``base_url`` می‌توان به سرویس‌های سازگار با OpenAI هم وصل شد. برای تست‌پذیری، یک
``completer`` قابل‌تزریق پذیرفته می‌شود تا بدون شبکه آزمایش شود.
"""

from __future__ import annotations

from collections.abc import Callable

_DEFAULT_SYSTEM_PROMPT = (
    "تو یک کارشناس تولید محتوای فروشگاهی فارسی هستی. متن‌ها را روان، جذاب و "
    "بهینه برای سئو بنویس و فقط خروجی نهایی را بده."
)

# امضای completer قابل‌تزریق: (messages, model) → متن خروجی
Completer = Callable[[list[dict], str], str]


class AIError(Exception):
    """خطای موتور هوش مصنوعی با پیام فارسی قابل‌نمایش."""

    def __init__(self, user_message: str, *, detail: str = "") -> None:
        super().__init__(user_message if not detail else f"{user_message} — {detail}")
        self.user_message = user_message
        self.detail = detail


class AIEngine:
    """بازنویسی متن محصول با مدل زبانی."""

    def __init__(
        self,
        api_key: str,
        *,
        model: str = "gpt-4o-mini",
        base_url: str = "",
        system_prompt: str = "",
        temperature: float = 0.7,
        completer: Completer | None = None,
    ) -> None:
        self._api_key = api_key or ""
        self._model = model or "gpt-4o-mini"
        self._base_url = base_url or ""
        self._system_prompt = system_prompt or _DEFAULT_SYSTEM_PROMPT
        self._temperature = temperature
        self._completer = completer

    @staticmethod
    def library_available() -> bool:
        try:
            import openai  # noqa: F401
            return True
        except ImportError:
            return False

    # ── فراخوانی پایه ────────────────────────────────────────────
    def _call(self, messages: list[dict]) -> str:
        if self._completer is not None:  # مسیر تست
            return self._completer(messages, self._model).strip()

        if not self._api_key:
            raise AIError("کلید API هوش مصنوعی تنظیم نشده است.")
        try:
            from openai import OpenAI
        except ImportError as exc:
            raise AIError(
                "کتابخانهٔ openai نصب نیست. با دستور «pip install openai» نصبش کنید.",
                detail=str(exc),
            ) from exc

        kwargs: dict = {"api_key": self._api_key}
        if self._base_url:
            kwargs["base_url"] = self._base_url
        try:
            client = OpenAI(**kwargs)
            response = client.chat.completions.create(
                model=self._model,
                messages=messages,
                temperature=self._temperature,
            )
            return (response.choices[0].message.content or "").strip()
        except Exception as exc:  # noqa: BLE001
            raise AIError("درخواست به سرویس هوش مصنوعی ناموفق بود.", detail=str(exc)) from exc

    def complete(self, instruction: str, *, content: str = "", context: str = "") -> str:
        """اجرای یک دستور آزاد روی یک متن و بازگرداندن خروجی."""
        user = instruction.strip()
        if context:
            user += f"\n\nزمینه:\n{context}"
        if content:
            user += f"\n\nمتن فعلی:\n{content}"
        messages = [
            {"role": "system", "content": self._system_prompt},
            {"role": "user", "content": user},
        ]
        return self._call(messages)

    # ── کمک‌متدهای پرکاربرد ──────────────────────────────────────
    def rewrite_description(
        self,
        product_name: str,
        current: str = "",
        instruction: str = "",
        *,
        short: bool = False,
    ) -> str:
        kind = "توضیح کوتاه (یک تا دو جمله)" if short else "توضیحات کامل و چندپاراگرافی"
        base = instruction.strip() or (
            f"یک {kind} حرفه‌ای، جذاب و سئوشده به زبان فارسی برای این محصول بنویس."
        )
        return self.complete(base, content=current, context=f"نام محصول: {product_name}")

    def rewrite_title(self, product_name: str, instruction: str = "") -> str:
        base = instruction.strip() or "یک عنوان کوتاه، جذاب و سئوشدهٔ فارسی برای این محصول بنویس."
        return self.complete(base, context=f"نام فعلی: {product_name}")
