from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.backend.main import app


class _DummyGraph:
    def compile(self):
        return self


def test_run_returns_error_event_when_model_output_is_not_json(monkeypatch):
    async def fake_run_graph_async(**_kwargs):
        return {
            "messages": [SimpleNamespace(content="not valid json")],
            "data": {"analyst_signals": {}, "current_prices": {}},
        }

    monkeypatch.setattr("app.backend.routes.hedge_fund.create_portfolio", lambda *_args, **_kwargs: {})
    monkeypatch.setattr("app.backend.routes.hedge_fund.create_graph", lambda *_args, **_kwargs: _DummyGraph())
    monkeypatch.setattr("app.backend.routes.hedge_fund.run_graph_async", fake_run_graph_async)

    response = TestClient(app).post(
        "/hedge-fund/run",
        json={
            "tickers": ["AAPL"],
            "graph_nodes": [{"id": "portfolio_manager_abc123"}],
            "graph_edges": [],
            "api_keys": {"openai": "test-key"},
        },
    )

    assert response.status_code == 200
    assert "event: error" in response.text
    assert "event: complete" not in response.text
    assert "invalid decision payload" in response.text
