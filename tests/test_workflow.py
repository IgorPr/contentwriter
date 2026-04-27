from models import ContentBrief, ContentPlan, DraftContent, EditFeedback
from workflow import build_content_graph


class FakeAgents:
    def __init__(self) -> None:
        self.write_calls = 0

    def write_draft(self, brief: ContentBrief, plan: ContentPlan, feedback: EditFeedback | None = None) -> DraftContent:
        del brief, plan, feedback
        self.write_calls += 1
        return DraftContent(
            content=f"Draft version {self.write_calls} with ai and marketing",
            word_count=8,
            keywords_used=["ai", "marketing"],
        )

    def review_draft(self, brief: ContentBrief, plan: ContentPlan, draft: DraftContent) -> EditFeedback:
        del brief, plan, draft
        if self.write_calls == 1:
            return EditFeedback(
                verdict="REVISION_NEEDED",
                issues=["Add a clearer ending"],
                tone_score=0.6,
                accuracy_score=0.8,
                structure_score=0.5,
            )
        return EditFeedback(
            verdict="APPROVED",
            issues=[],
            tone_score=0.9,
            accuracy_score=0.9,
            structure_score=0.9,
        )


def test_graph_loops_until_editor_approves() -> None:
    agents = FakeAgents()
    graph = build_content_graph(agents)
    state = graph.invoke(
        {
            "brief": ContentBrief(
                topic="AI for marketing",
                target_audience="founders",
                channel="LinkedIn",
                tone="simple",
                word_count=250,
            ),
            "plan": ContentPlan(
                outline=["intro", "tips", "ending"],
                keywords=["ai", "marketing"],
                key_messages=["AI should save time"],
                target_audience="founders",
                tone="simple",
            ),
            "revision_count": 0,
            "max_revisions": 5,
        }
    )

    assert agents.write_calls == 2
    assert state["feedback"].verdict == "APPROVED"
    assert "Draft version 2" in state["draft"].content
