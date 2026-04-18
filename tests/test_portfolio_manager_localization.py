from src.agents.portfolio_manager import generate_trading_decision


def test_generate_trading_decision_requests_simplified_chinese(monkeypatch):
    def fake_call_llm(prompt, pydantic_model, **kwargs):
        prompt_text = "\n".join(message.content for message in prompt.to_messages())
        assert "简体中文" in prompt_text
        return pydantic_model(
            decisions={
                "300750": {
                    "action": "hold",
                    "quantity": 0,
                    "confidence": 21,
                    "reasoning": "中性信号且置信度较低，维持不动。",
                }
            }
        )

    monkeypatch.setattr("src.agents.portfolio_manager.call_llm", fake_call_llm)

    result = generate_trading_decision(
        tickers=["300750"],
        signals_by_ticker={"300750": {"aswath_damodaran_agent": {"sig": "neutral", "conf": 21}}},
        current_prices={"300750": 250.0},
        max_shares={"300750": 100},
        portfolio={"cash": 100000.0, "positions": {}, "margin_requirement": 0.5, "margin_used": 0.0, "equity": 100000.0},
        agent_id="portfolio_manager_agent",
        state={"metadata": {}},
    )

    assert result.decisions["300750"].reasoning == "中性信号且置信度较低，维持不动。"


def test_generate_trading_decision_uses_chinese_defaults(monkeypatch):
    def fake_call_llm(prompt, pydantic_model, default_factory=None, **kwargs):
        return default_factory()

    monkeypatch.setattr("src.agents.portfolio_manager.call_llm", fake_call_llm)

    result = generate_trading_decision(
        tickers=["300750"],
        signals_by_ticker={"300750": {"aswath_damodaran_agent": {"sig": "neutral", "conf": 21}}},
        current_prices={"300750": 250.0},
        max_shares={"300750": 100},
        portfolio={"cash": 100000.0, "positions": {}, "margin_requirement": 0.5, "margin_used": 0.0, "equity": 100000.0},
        agent_id="portfolio_manager_agent",
        state={"metadata": {}},
    )

    assert result.decisions["300750"].reasoning == "默认决策：持有"
