from __future__ import annotations

from typing import Any

from langchain_openai import ChatOpenAI

from settings import settings


def build_llm() -> ChatOpenAI:
    # Створюємо клієнт OpenAI через LangChain-обгортку.
    # Ключ і модель беремо з налаштувань, щоб не хардкодити їх у коді.
    return ChatOpenAI(
        model=settings.openai_model,
        api_key=settings.openai_api_key.get_secret_value(),
        temperature=0.2,
    )


def invoke_text(llm: Any, prompt: str) -> str:
    # Допоміжна функція для випадків, коли треба "нормалізувати"
    # різні формати відповіді моделі до простого рядка.
    result = llm.invoke(prompt)
    content = getattr(result, "content", result)
    if isinstance(content, list):
        return "\n".join(str(item) for item in content)
    return str(content).strip()
