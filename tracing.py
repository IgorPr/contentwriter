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
        from langfuse import Langfuse
        from langfuse.langchain import CallbackHandler
    except Exception as error:
        print(f"[langfuse] disabled: {error}")
        return None

    # Langfuse v4 створює callback через get_client(), тому спочатку
    # явно реєструємо клієнт з ключами з налаштувань.
    langfuse_client = Langfuse(
        secret_key=settings.langfuse_secret_key.get_secret_value(),
        public_key=settings.langfuse_public_key,
        host=settings.langfuse_base_url,
    )

    try:
        langfuse_client.auth_check()
    except Exception as error:
        print(f"[langfuse] disabled: auth check failed for {settings.langfuse_base_url}: {error}")
        langfuse_client.shutdown()
        return None

    print(f"[langfuse] enabled: {settings.langfuse_base_url}")

    # Повертаємо callback, який можна передавати в config викликів LLM.
    return CallbackHandler(public_key=settings.langfuse_public_key)


def flush_langfuse() -> None:
    if not settings.langfuse_secret_key or not settings.langfuse_public_key:
        return

    try:
        from langfuse import get_client

        get_client(public_key=settings.langfuse_public_key).flush()
    except Exception as error:
        print(f"[langfuse] flush failed: {error}")
