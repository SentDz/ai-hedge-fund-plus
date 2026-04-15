from types import SimpleNamespace

from app.backend.services.custom_model_service import CustomModelService


def test_normalize_base_url_strips_trailing_slash():
    assert CustomModelService.normalize_base_url("http://localhost:4000/v1/") == "http://localhost:4000/v1"


def test_build_model_payload_marks_custom_source():
    model = SimpleNamespace(
        id=7,
        display_name="My Local Model",
        model_name="my-model",
        supports_json_mode=False,
    )
    endpoint = SimpleNamespace(
        id=3,
        name="Local Gateway",
        provider_label="OpenAI Compatible",
    )

    payload = CustomModelService.build_model_payload(model, endpoint)

    assert payload["id"] == 7
    assert payload["source_type"] == "custom"
    assert payload["endpoint_id"] == 3
    assert payload["endpoint_name"] == "Local Gateway"
    assert payload["provider"] == "OpenAI Compatible"
    assert payload["supports_json_mode"] is False
