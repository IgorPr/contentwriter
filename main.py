from __future__ import annotations

from content_agents import ContentAgents
from llm_utils import build_llm
from models import ContentBrief
from settings import settings
from simple_tools import save_markdown
from tracing import build_langfuse_handler, flush_langfuse
from workflow import build_content_graph


def ask_brief() -> ContentBrief:
    # Це початкова точка взаємодії з користувачем у CLI.
    # Функція покроково збирає всі дані, з яких далі будується
    # стратегія, драфт і редакторська перевірка.
    print("Simple content pipeline")
    topic = input("Topic: ").strip()
    audience = input("Target audience: ").strip()
    channel = input("Channel: ").strip()
    tone = input("Tone: ").strip()
    # Якщо користувач просто натисне Enter, беремо значення за замовчуванням.
    # Це дозволяє не зупиняти сценарій через відсутність необов'язкового числа.
    word_count = int(input("Word count: ").strip() or "300")
    return ContentBrief(
        topic=topic,
        target_audience=audience,
        channel=channel,
        tone=tone,
        word_count=word_count,
    )


def approve_plan(agents: ContentAgents, brief: ContentBrief):
    # Між стратегом і райтером тут реалізовано human-in-the-loop:
    # стратег пропонує план, а користувач може його прийняти або
    # повернути з додатковими побажаннями.
    feedback = ""
    while True:
        plan = agents.make_plan(brief, feedback)
        print("\nPLAN")
        print(f"outline: {plan.outline}")
        print(f"keywords: {plan.keywords}")
        print(f"messages: {plan.key_messages}")
        print(f"audience: {plan.target_audience}")
        print(f"tone: {plan.tone}")

        answer = input("\nApprove plan? (y/n): ").strip().lower()
        if answer == "y":
            return plan

        feedback = input("What should be changed?: ").strip() or "Make the plan simpler."


def main() -> None:
    # 1. Збираємо brief від користувача.
    brief = ask_brief()

    # 2. Готуємо список callback-обробників для трасування.
    # Якщо Langfuse не налаштований, список просто залишиться порожнім.
    callbacks = []
    langfuse_handler = build_langfuse_handler()
    if langfuse_handler:
        callbacks.append(langfuse_handler)

    # 3. Створюємо LLM-клієнт і об'єкт з трьома ролями агентів.
    llm = build_llm()
    agents = ContentAgents(llm=llm, data_dir=settings.data_dir, callbacks=callbacks)

    # 4. Перед запуском основного пайплайна користувач має підтвердити план.
    plan = approve_plan(agents, brief)

    # 5. Будуємо граф з вузлів writer/editor і запускаємо його
    # з початковим станом. Саме тут відбувається цикл ревізій.
    graph = build_content_graph(agents)
    state = graph.invoke(
        {
            "brief": brief,
            "plan": plan,
            "revision_count": 0,
            "max_revisions": settings.max_revisions,
        }
    )

    draft = state["draft"]
    feedback = state["feedback"]
    file_name = brief.topic.lower().replace(" ", "_") + ".md"

    # 6. Після завершення циклу записуємо фінальний текст у markdown-файл.
    file_path = save_markdown(f"{settings.output_dir}/{file_name}", draft.content)

    print("\nFINAL DRAFT")
    print(draft.content)
    print("\nEDITOR VERDICT")
    print(feedback.model_dump())
    print(f"\nSaved to: {file_path}")
    flush_langfuse()


if __name__ == "__main__":
    main()
