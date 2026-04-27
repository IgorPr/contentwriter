from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from content_agents import ContentAgents
from models import EditFeedback, PipelineState


def writer_node(state: PipelineState, agents: ContentAgents) -> PipelineState:
    # Writer читає brief і plan зі спільного стану.
    # Якщо редактор уже залишив feedback, він також передається райтеру
    # для наступної версії тексту.
    feedback: EditFeedback | None = state.get("feedback")
    draft = agents.write_draft(state["brief"], state["plan"], feedback)
    return {"draft": draft}


def editor_node(state: PipelineState, agents: ContentAgents) -> PipelineState:
    # Editor оцінює поточний draft і повертає структурований фідбек.
    feedback = agents.review_draft(state["brief"], state["plan"], state["draft"])
    revision_count = state.get("revision_count", 0)
    if feedback.verdict == "REVISION_NEEDED":
        # Лічильник збільшуємо лише тоді, коли справді потрібна нова ітерація.
        revision_count += 1
    return {"feedback": feedback, "revision_count": revision_count}


def route_after_editor(state: PipelineState) -> str:
    # Після редактора є три сценарії:
    # 1. APPROVED -> завершуємо граф
    # 2. досягнуто ліміт ревізій -> теж завершуємо граф
    # 3. інакше повертаємося до writer для ще однієї спроби
    feedback = state["feedback"]
    if feedback.verdict == "APPROVED":
        return "end"
    if state.get("revision_count", 0) >= state.get("max_revisions", 5):
        return "end"
    return "writer"


def build_content_graph(agents: ContentAgents):
    # StateGraph описує вузли та переходи між ними.
    # Тут ми явно задаємо простий цикл writer <-> editor.
    graph = StateGraph(PipelineState)
    graph.add_node("writer", lambda state: writer_node(state, agents))
    graph.add_node("editor", lambda state: editor_node(state, agents))

    # START -> writer: перший драфт створює райтер.
    graph.add_edge(START, "writer")
    # writer -> editor: кожен драфт іде на перевірку.
    graph.add_edge("writer", "editor")
    graph.add_conditional_edges(
        "editor",
        route_after_editor,
        {"writer": "writer", "end": END},
    )
    # compile() перетворює декларативний опис графа на об'єкт,
    # який уже можна запускати через invoke().
    return graph.compile()
