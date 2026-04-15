from app.backend.models.schemas import AgentModelConfig, HedgeFundRequest
from src.llm.models import ModelProvider


def test_get_agent_model_selection_prefers_custom_model_id():
    request = HedgeFundRequest(
        tickers=["AAPL"],
        graph_nodes=[],
        graph_edges=[],
        agent_models=[
            AgentModelConfig(
                agent_id="charlie_munger",
                model_id=42,
                model_name="ignored-name",
                model_provider=ModelProvider.OPENAI,
            )
        ],
        model_name="gpt-4.1",
        model_provider=ModelProvider.OPENAI,
    )

    selection = request.get_agent_model_selection("charlie_munger_ab12cd")

    assert selection["model_id"] == 42
    assert selection["model_name"] == "ignored-name"
    assert selection["model_provider"] == ModelProvider.OPENAI


def test_get_agent_model_selection_falls_back_to_global_defaults():
    request = HedgeFundRequest(
        tickers=["AAPL"],
        graph_nodes=[],
        graph_edges=[],
        model_name="gpt-4.1",
        model_provider=ModelProvider.OPENAI,
    )

    selection = request.get_agent_model_selection("warren_buffett_zz99yy")

    assert selection["model_id"] is None
    assert selection["model_name"] == "gpt-4.1"
    assert selection["model_provider"] == ModelProvider.OPENAI
