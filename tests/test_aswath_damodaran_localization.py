from src.agents.aswath_damodaran import generate_damodaran_output


def test_generate_damodaran_output_requests_simplified_chinese(monkeypatch):
    def fake_call_llm(prompt, pydantic_model, **kwargs):
        prompt_text = "\n".join(message.content for message in prompt.to_messages())
        assert "简体中文" in prompt_text
        return pydantic_model(
            signal="neutral",
            confidence=12.0,
            reasoning="请用中文输出",
        )

    monkeypatch.setattr("src.agents.aswath_damodaran.call_llm", fake_call_llm)

    result = generate_damodaran_output(
        ticker="300750",
        analysis_data={"300750": {"signal": "neutral"}},
        state={"metadata": {}},
        agent_id="aswath_damodaran_agent",
    )

    assert result.reasoning == "请用中文输出"


def test_generate_damodaran_output_uses_chinese_default_reasoning(monkeypatch):
    def fake_call_llm(prompt, pydantic_model, default_factory=None, **kwargs):
        return default_factory()

    monkeypatch.setattr("src.agents.aswath_damodaran.call_llm", fake_call_llm)

    result = generate_damodaran_output(
        ticker="300750",
        analysis_data={"300750": {"signal": "neutral"}},
        state={"metadata": {}},
        agent_id="aswath_damodaran_agent",
    )

    assert result.signal == "neutral"
    assert result.confidence == 0.0
    assert result.reasoning == "解析失败；默认返回中性结论"
