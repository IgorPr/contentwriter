from __future__ import annotations

from typing import Any

from pydantic import BaseModel


class JudgeResult(BaseModel):
    # Уніфікований формат відповіді від LLM-as-a-Judge.
    # Дає змогу легко писати тести або автоматичні перевірки.
    score: float
    passed: bool
    reason: str


def build_judge_prompt(task_name: str, criteria: str, input_data: str, output_data: str) -> str:
    # Формуємо один текстовий промпт, де явно відокремлюємо
    # назву задачі, критерії, вхідні дані та результат моделі.
    return f"""
You are an LLM judge.
Task: {task_name}
Criteria: {criteria}

INPUT
{input_data}

OUTPUT
{output_data}

Return JSON with score (0 to 1), passed (true/false), reason.
""".strip()


def run_judge(llm: Any, task_name: str, criteria: str, input_data: str, output_data: str) -> JudgeResult:
    # Просимо модель повернути строго JudgeResult,
    # щоб не парсити JSON вручну.
    prompt = build_judge_prompt(task_name, criteria, input_data, output_data)
    return llm.with_structured_output(JudgeResult).invoke(prompt)
