from __future__ import annotations

from typing import Any

from settings import settings


def build_langfuse_handler() -> Any | None:
    # Якщо ключі Langfuse не задані, просто не вмикаємо трасування.
    # Це дозволяє проєкту працювати і без додаткової observability-інфраструктури.
    if not settings.langfuse_secret_key or not settings.langfuse_public_key:
        return None

    try:
        # Імпорт робимо всередині функції, щоб відсутність пакета
        # не ламала запуск у середовищах, де Langfuse не використовується.
        from langfuse.callback import CallbackHandler
    except Exception:
        return None

    # Повертаємо callback, який можна передавати в config викликів LLM.
    return CallbackHandler(
        secret_key=settings.langfuse_secret_key.get_secret_value(),
        public_key=settings.langfuse_public_key,
        host=settings.langfuse_host,
    )
