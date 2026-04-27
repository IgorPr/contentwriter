from __future__ import annotations

from typing import Any

from models import ContentBrief, ContentPlan, DraftContent, EditFeedback
from simple_tools import simple_rag_search, web_search


class ContentAgents:
    def __init__(self, llm: Any, data_dir: str, callbacks: list[Any] | None = None) -> None:
        # Один клас інкапсулює три ролі:
        # strategist, writer і editor.
        # Це спрощує передачу спільних залежностей, таких як LLM, шлях до даних і callbacks.
        self.llm = llm
        self.data_dir = data_dir
        self.callbacks = callbacks or []
        self.model_name = self._detect_model_name(llm)

    @staticmethod
    def _detect_model_name(llm: Any) -> str:
        # LangChain-моделі можуть зберігати назву у різних полях залежно від версії.
        for attr in ("model_name", "model"):
            value = getattr(llm, attr, None)
            if value:
                return str(value)
        return "unknown"

    def _print_agent_model(self, agent_name: str) -> None:
        print(f"[agent:{agent_name}] model: {self.model_name}")

    def make_plan(self, brief: ContentBrief, extra_feedback: str = "") -> ContentPlan:
        # Спочатку підтягуємо локальні бренд-матеріали з data/.
        # Це дуже спрощена форма RAG: ми не будуємо векторний індекс,
        # а просто шукаємо релевантні шматки тексту за словами з теми.
        brand_notes = simple_rag_search(brief.topic, self.data_dir)

        # Далі робимо веб-пошук, щоб стратег міг спиратися не лише на локальні,
        # а й на зовнішні підказки по темі, каналу та аудиторії.
        search_notes = web_search(f"{brief.topic} for {brief.channel} {brief.target_audience}")
        prompt = f"""
You are a beginner-friendly content strategist.
Make a very simple plan for the brief below.

BRIEF
topic: {brief.topic}
audience: {brief.target_audience}
channel: {brief.channel}
tone: {brief.tone}
word_count: {brief.word_count}

LOCAL BRAND NOTES
{brand_notes}

SEARCH NOTES
{search_notes}

USER FEEDBACK
{extra_feedback or "No extra feedback"}
"""
        # with_structured_output(ContentPlan) змушує модель повернути
        # дані у формі pydantic-моделі, а не довільного тексту.
        self._print_agent_model("strategist")
        return self.llm.with_structured_output(ContentPlan).invoke(
            prompt,
            config={"callbacks": self.callbacks, "metadata": {"agent": "strategist"}},
        )

    def write_draft(self, brief: ContentBrief, plan: ContentPlan, feedback: EditFeedback | None = None) -> DraftContent:
        # Якщо редактор уже залишав зауваження, передаємо їх райтеру
        # як вхід для наступної ітерації переписування.
        feedback_text = "No editor feedback yet."
        if feedback:
            feedback_text = "\n".join(feedback.issues) or "Please improve the draft."

        # Writer також може підглянути додаткові факти або статистику,
        # щоб драфт не спирався лише на план.
        search_notes = web_search(f"{brief.topic} facts statistics for {brief.target_audience}")

        prompt = f"""
You are a simple writer agent.
Write content that sounds natural and clear.

BRIEF
topic: {brief.topic}
audience: {brief.target_audience}
channel: {brief.channel}
tone: {brief.tone}
word_count: {brief.word_count}

PLAN
outline: {plan.outline}
keywords: {plan.keywords}
key_messages: {plan.key_messages}

EDITOR FEEDBACK
{feedback_text}

FACTS AND STATISTICS NOTES
{search_notes}

Write only the final content body.
"""
        # На відміну від плану та фідбеку редактора, тут ми просимо
        # звичайний текст, а структуру формуємо вже самі в Python.
        self._print_agent_model("writer")
        content = self.llm.invoke(
            prompt,
            config={"callbacks": self.callbacks, "metadata": {"agent": "writer"}},
        ).content

        text = str(content).strip()
        # Додаткова проста перевірка: дивимось, які з ключових слів
        # реально з'явилися у фінальному тексті.
        keywords_used = [keyword for keyword in plan.keywords if keyword.lower() in text.lower()]
        return DraftContent(
            content=text,
            word_count=len(text.split()),
            keywords_used=keywords_used,
        )

    def review_draft(self, brief: ContentBrief, plan: ContentPlan, draft: DraftContent) -> EditFeedback:
        # Для редактора виконуємо окремий пошук з акцентом на fact check.
        # Це не гарантує повної фактологічної точності, але дає моделі
        # додатковий контекст для базової перевірки.
        search_notes = web_search(f"fact check {brief.topic}")
        prompt = f"""
You are a strict but helpful editor.
Check tone, structure and basic factual confidence.

BRIEF
topic: {brief.topic}
audience: {brief.target_audience}
channel: {brief.channel}
tone: {brief.tone}

PLAN
outline: {plan.outline}
keywords: {plan.keywords}
key_messages: {plan.key_messages}

DRAFT
{draft.content}

FACT CHECK NOTES
{search_notes}

Approve only if the text is on-topic, readable and follows the plan.
"""
        # Редактор також повертає жорстко структурований результат,
        # який потім використовує LangGraph для маршрутизації.
        self._print_agent_model("editor")
        return self.llm.with_structured_output(EditFeedback).invoke(
            prompt,
            config={"callbacks": self.callbacks, "metadata": {"agent": "editor"}},
        )
