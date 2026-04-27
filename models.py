from typing import Literal, TypedDict

from pydantic import BaseModel, Field


class ContentBrief(BaseModel):
    # Базовий вхідний контракт для всього пайплайна.
    # Усі наступні агенти орієнтуються саме на ці поля.
    topic: str = Field(..., description="What do we write about")
    target_audience: str = Field(..., description="Who will read this")
    channel: str = Field(..., description="Where the content will be posted")
    tone: str = Field(..., description="Brand voice or vibe")
    word_count: int = Field(..., ge=50, description="Approximate size")


class ContentPlan(BaseModel):
    # Структурований результат роботи стратега.
    # Важливо, що це не просто текст, а чітка схема для райтера.
    outline: list[str]
    keywords: list[str]
    key_messages: list[str]
    target_audience: str
    tone: str


class DraftContent(BaseModel):
    # Результат роботи райтера:
    # готовий текст плюс кілька допоміжних метрик для контролю.
    content: str
    word_count: int
    keywords_used: list[str]


class EditFeedback(BaseModel):
    # Структурована відповідь редактора.
    # Саме verdict керує тим, чи завершиться граф, чи піде ще одна ревізія.
    verdict: Literal["APPROVED", "REVISION_NEEDED"]
    issues: list[str]
    tone_score: float
    accuracy_score: float
    structure_score: float


class PipelineState(TypedDict, total=False):
    # TypedDict описує спільний стан LangGraph.
    # Різні вузли читають і оновлюють лише частину цього словника.
    brief: ContentBrief
    plan: ContentPlan
    draft: DraftContent
    feedback: EditFeedback
    brand_notes: str
    search_notes: str
    revision_count: int
    max_revisions: int
    output_file: str
