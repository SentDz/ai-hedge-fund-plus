from pydantic import BaseModel

from src.utils.llm import call_llm, extract_json_from_response


class SignalModel(BaseModel):
    signal: str
    confidence: float
    reasoning: str


class FakeResponse:
    def __init__(self, content):
        self.content = content


class FakeStructuredLLM:
    def invoke(self, prompt):
        raise ValueError("structured parsing failed")


class FakeLLM:
    def __init__(self, raw_content: str):
        self.raw_content = raw_content

    def with_structured_output(self, *args, **kwargs):
        return FakeStructuredLLM()

    def invoke(self, prompt):
        return FakeResponse(self.raw_content)


def test_extract_json_from_response_accepts_plain_json():
    parsed = extract_json_from_response('{"signal":"neutral","confidence":12.5,"reasoning":"ok"}')

    assert parsed == {
        "signal": "neutral",
        "confidence": 12.5,
        "reasoning": "ok",
    }


def test_call_llm_falls_back_to_raw_json_when_structured_output_fails(monkeypatch):
    monkeypatch.setattr(
        "src.utils.llm.get_agent_model_selection",
        lambda state, agent_name: {"model_id": 1, "model_name": "fake-model", "model_provider": "OpenAI Compatible"},
    )
    monkeypatch.setattr(
        "src.utils.llm.CustomModelService.get_runtime_model_config",
        lambda model_id: {
            "model_name": "fake-model",
            "base_url": "http://example.invalid",
            "api_key": "fake-key",
            "headers": {},
            "supports_json_mode": True,
        },
    )
    monkeypatch.setattr(
        "src.utils.llm.get_openai_compatible_model",
        lambda *args, **kwargs: FakeLLM('{"signal":"bullish","confidence":77,"reasoning":"Recovered from raw JSON"}'),
    )

    result = call_llm(
        prompt="ignored",
        pydantic_model=SignalModel,
        agent_name="aswath_damodaran_slcmhy",
        state={"metadata": {"request": object()}},
    )

    assert result.signal == "bullish"
    assert result.confidence == 77.0
    assert result.reasoning == "Recovered from raw JSON"
