from pydantic import BaseModel
from langchain_core.prompts import ChatPromptTemplate

from src.utils.llm import call_llm, create_default_response, extract_json_from_response


class SignalModel(BaseModel):
    signal: str
    confidence: float
    reasoning: str


class NestedDecisionModel(BaseModel):
    action: str
    reasoning: str


class NestedOutputModel(BaseModel):
    decisions: dict[str, NestedDecisionModel]


class FakeResponse:
    def __init__(self, content):
        self.content = content


class FakeStructuredLLM:
    def invoke(self, prompt):
        raise ValueError("structured parsing failed")


class FakeLLM:
    def __init__(self, raw_content: str):
        self.raw_content = raw_content
        self.last_prompt = None

    def with_structured_output(self, *args, **kwargs):
        return FakeStructuredLLM()

    def invoke(self, prompt):
        self.last_prompt = prompt
        return FakeResponse(self.raw_content)


def test_extract_json_from_response_accepts_plain_json():
    parsed = extract_json_from_response('{"signal":"neutral","confidence":12.5,"reasoning":"ok"}')

    assert parsed == {
        "signal": "neutral",
        "confidence": 12.5,
        "reasoning": "ok",
    }


def test_call_llm_falls_back_to_raw_json_when_structured_output_fails(monkeypatch):
    fake_llm = FakeLLM('{"signal":"bullish","confidence":77,"reasoning":"Recovered from raw JSON"}')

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
        lambda *args, **kwargs: fake_llm,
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
    assert "\u7b80\u4f53\u4e2d\u6587" in fake_llm.last_prompt


def test_call_llm_appends_simplified_chinese_instruction_for_chat_prompts(monkeypatch):
    fake_llm = FakeLLM('{"signal":"neutral","confidence":55,"reasoning":"ok"}')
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
        lambda *args, **kwargs: fake_llm,
    )

    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", "You are an investing analyst."),
            ("human", "Analyze this stock and return JSON."),
        ]
    ).invoke({})

    result = call_llm(
        prompt=prompt,
        pydantic_model=SignalModel,
        agent_name="ben_graham_agent",
        state={"metadata": {"request": object()}},
    )

    prompt_text = "\n".join(message.content for message in fake_llm.last_prompt.to_messages())

    assert result.signal == "neutral"
    assert result.confidence == 55.0
    assert result.reasoning == "ok"
    assert "\u7b80\u4f53\u4e2d\u6587" in prompt_text


def test_create_default_response_localizes_reasoning_to_simplified_chinese():
    result = create_default_response(SignalModel)

    assert result.signal == "Error in analysis, using default"
    assert result.confidence == 0.0
    assert "\u9ed8\u8ba4" in result.reasoning


def test_call_llm_appends_simplified_chinese_instruction_for_nested_reasoning_fields(monkeypatch):
    fake_llm = FakeLLM('{"decisions":{"300750":{"action":"hold","reasoning":"ok"}}}')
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
        lambda *args, **kwargs: fake_llm,
    )

    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", "You are a portfolio manager."),
            ("human", "Return JSON decisions only."),
        ]
    ).invoke({})

    result = call_llm(
        prompt=prompt,
        pydantic_model=NestedOutputModel,
        agent_name="portfolio_manager_agent",
        state={"metadata": {"request": object()}},
    )

    prompt_text = "\n".join(message.content for message in fake_llm.last_prompt.to_messages())

    assert result.decisions["300750"].action == "hold"
    assert result.decisions["300750"].reasoning == "ok"
    assert "\u7b80\u4f53\u4e2d\u6587" in prompt_text
