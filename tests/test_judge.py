from judge import build_judge_prompt


def test_judge_prompt_contains_main_parts() -> None:
    prompt = build_judge_prompt(
        task_name="writer quality",
        criteria="must follow the plan",
        input_data="brief here",
        output_data="draft here",
    )

    assert "writer quality" in prompt
    assert "must follow the plan" in prompt
    assert "brief here" in prompt
    assert "draft here" in prompt
