"""Helper functions for LLM"""

import json
from typing import Any, get_args, get_origin

from langchain_core.messages import SystemMessage
from langchain_core.prompt_values import ChatPromptValue
from pydantic import BaseModel
from app.backend.services.custom_model_service import CustomModelService
from src.llm.models import get_model, get_model_info, get_openai_compatible_model
from src.utils.progress import progress
from src.graph.state import AgentState


SIMPLIFIED_CHINESE_REASONING_INSTRUCTION = (
    "Return every reasoning field entirely in Simplified Chinese (简体中文). "
    "Keep JSON keys and enum values unchanged."
)


def build_pydantic_from_response(
    response_content: any,
    pydantic_model: type[BaseModel],
) -> BaseModel | None:
    """Best-effort conversion from raw model content to the target Pydantic model."""
    if isinstance(response_content, BaseModel):
        return response_content

    if isinstance(response_content, dict):
        return pydantic_model(**response_content)

    if isinstance(response_content, str):
        parsed_result = extract_json_from_response(response_content)
        if parsed_result:
            return pydantic_model(**parsed_result)

    return None


def call_llm(
    prompt: any,
    pydantic_model: type[BaseModel],
    agent_name: str | None = None,
    state: AgentState | None = None,
    max_retries: int = 3,
    default_factory=None,
) -> BaseModel:
    """
    Makes an LLM call with retry logic, handling both JSON supported and non-JSON supported models.

    Args:
        prompt: The prompt to send to the LLM
        pydantic_model: The Pydantic model class to structure the output
        agent_name: Optional name of the agent for progress updates and model config extraction
        state: Optional state object to extract agent-specific model configuration
        max_retries: Maximum number of retries (default: 3)
        default_factory: Optional factory function to create default response on failure

    Returns:
        An instance of the specified Pydantic model
    """
    
    prompt = enforce_simplified_chinese_reasoning(prompt, pydantic_model)

    # Extract model configuration if state is provided and agent_name is available
    selection = None
    if state and agent_name:
        selection = get_agent_model_selection(state, agent_name)
        model_name = selection["model_name"]
        model_provider = selection["model_provider"]
    else:
        # Use system defaults when no state or agent_name is provided
        model_name = "gpt-4.1"
        model_provider = "OPENAI"

    # Extract API keys from state if available
    api_keys = None
    if state:
        request = state.get("metadata", {}).get("request")
        if request and hasattr(request, 'api_keys'):
            api_keys = request.api_keys

    custom_runtime_model = None
    if selection and selection.get("model_id"):
        custom_runtime_model = CustomModelService.get_runtime_model_config(selection["model_id"])
        if not custom_runtime_model:
            raise ValueError(f"Custom model id {selection['model_id']} was not found or is inactive.")
        llm = get_openai_compatible_model(
            custom_runtime_model["model_name"],
            base_url=custom_runtime_model["base_url"],
            api_key=custom_runtime_model.get("api_key"),
            headers=custom_runtime_model.get("headers"),
        )
        has_json_mode = bool(custom_runtime_model.get("supports_json_mode", True))
    else:
        model_info = get_model_info(model_name, model_provider)
        llm = get_model(model_name, model_provider, api_keys)
        has_json_mode = not (model_info and not model_info.has_json_mode())

    base_llm = llm

    # For non-JSON support models, we can use structured output
    if has_json_mode:
        llm = llm.with_structured_output(
            pydantic_model,
            method="json_mode",
        )

    # Call the LLM with retries
    for attempt in range(max_retries):
        try:
            # Call the LLM
            if has_json_mode:
                try:
                    result = llm.invoke(prompt)
                    parsed_model = build_pydantic_from_response(result, pydantic_model)
                    if parsed_model:
                        return parsed_model
                    return result
                except Exception:
                    raw_result = base_llm.invoke(prompt)
                    parsed_model = build_pydantic_from_response(raw_result.content, pydantic_model)
                    if parsed_model:
                        return parsed_model
                    raise
            else:
                result = base_llm.invoke(prompt)
                parsed_model = build_pydantic_from_response(result.content, pydantic_model)
                if parsed_model:
                    return parsed_model
                raise ValueError("Could not parse JSON response from model output")

        except Exception as e:
            if agent_name:
                progress.update_status(agent_name, None, f"Error - retry {attempt + 1}/{max_retries}")

            if attempt == max_retries - 1:
                print(f"Error in LLM call after {max_retries} attempts: {e}")
                # Use default_factory if provided, otherwise create a basic default
                if default_factory:
                    return default_factory()
                return create_default_response(pydantic_model)

    # This should never be reached due to the retry logic above
    return create_default_response(pydantic_model)


def create_default_response(model_class: type[BaseModel]) -> BaseModel:
    """Creates a safe default response based on the model's fields."""
    default_values = {}
    for field_name, field in model_class.model_fields.items():
        if field.annotation == str and field_name == "reasoning":
            default_values[field_name] = "默认分析：模型调用失败，已返回默认结果"
        elif field.annotation == str:
            default_values[field_name] = "Error in analysis, using default"
        elif field.annotation == float:
            default_values[field_name] = 0.0
        elif field.annotation == int:
            default_values[field_name] = 0
        elif hasattr(field.annotation, "__origin__") and field.annotation.__origin__ == dict:
            default_values[field_name] = {}
        else:
            # For other types (like Literal), try to use the first allowed value
            if hasattr(field.annotation, "__args__"):
                default_values[field_name] = field.annotation.__args__[0]
            else:
                default_values[field_name] = None

    return model_class(**default_values)


def enforce_simplified_chinese_reasoning(prompt: Any, pydantic_model: type[BaseModel]) -> Any:
    """Adds a shared reasoning-language instruction for outputs that contain reasoning fields."""
    if not model_requires_reasoning_field(pydantic_model):
        return prompt

    if prompt_mentions_simplified_chinese(prompt):
        return prompt

    if isinstance(prompt, str):
        return f"{prompt}\n\nAdditional requirement: {SIMPLIFIED_CHINESE_REASONING_INSTRUCTION}"

    if hasattr(prompt, "to_messages"):
        return ChatPromptValue(
            messages=[
                SystemMessage(content=SIMPLIFIED_CHINESE_REASONING_INSTRUCTION),
                *prompt.to_messages(),
            ]
        )

    if isinstance(prompt, list):
        return [SystemMessage(content=SIMPLIFIED_CHINESE_REASONING_INSTRUCTION), *prompt]

    return prompt


def prompt_mentions_simplified_chinese(prompt: Any) -> bool:
    """Returns True when the prompt already includes a Simplified Chinese requirement."""
    if isinstance(prompt, str):
        return "简体中文" in prompt

    if hasattr(prompt, "to_messages"):
        return any("简体中文" in stringify_prompt_content(message.content) for message in prompt.to_messages())

    if isinstance(prompt, list):
        return any("简体中文" in stringify_prompt_content(getattr(message, "content", message)) for message in prompt)

    return False


def stringify_prompt_content(content: Any) -> str:
    """Converts LangChain message content into searchable text."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, dict):
                text = item.get("text")
                if text:
                    parts.append(str(text))
            else:
                parts.append(str(item))
        return "\n".join(parts)
    return str(content)


def model_requires_reasoning_field(model_class: type[BaseModel]) -> bool:
    """Detects whether a Pydantic model contains a reasoning field directly or in nested models."""
    return annotation_contains_reasoning(model_class, seen=set())


def annotation_contains_reasoning(annotation: Any, seen: set[Any]) -> bool:
    """Recursively inspects typing annotations for nested reasoning fields."""
    if annotation in seen:
        return False
    seen.add(annotation)

    if isinstance(annotation, type) and issubclass(annotation, BaseModel):
        if "reasoning" in annotation.model_fields:
            return True
        return any(annotation_contains_reasoning(field.annotation, seen) for field in annotation.model_fields.values())

    origin = get_origin(annotation)
    if origin is None:
        return False

    return any(annotation_contains_reasoning(arg, seen) for arg in get_args(annotation))


def extract_json_from_response(content: str) -> dict | None:
    """Extracts JSON from markdown-formatted response."""
    try:
        stripped = content.strip()
        if stripped.startswith("{") or stripped.startswith("["):
            parsed = json.loads(stripped)
            if isinstance(parsed, dict):
                return parsed

        json_start = content.find("```json")
        if json_start != -1:
            json_text = content[json_start + 7 :]  # Skip past ```json
            json_end = json_text.find("```")
            if json_end != -1:
                json_text = json_text[:json_end].strip()
                parsed = json.loads(json_text)
                if isinstance(parsed, dict):
                    return parsed
    except Exception as e:
        print(f"Error extracting JSON from response: {e}")
    return None


def get_agent_model_selection(state, agent_name):
    """
    Get the model selection for a specific agent from state.
    Supports either builtin models or custom model ids.
    """
    request = state.get("metadata", {}).get("request")

    if request and hasattr(request, "get_agent_model_selection"):
        selection = request.get_agent_model_selection(agent_name)
        if selection:
            model_provider = selection.get("model_provider")
            if hasattr(model_provider, "value"):
                model_provider = model_provider.value
            return {
                "model_id": selection.get("model_id"),
                "model_name": selection.get("model_name") or state.get("metadata", {}).get("model_name") or "gpt-4.1",
                "model_provider": model_provider or state.get("metadata", {}).get("model_provider") or "OPENAI",
            }

    model_name, model_provider = get_agent_model_config(state, agent_name)
    return {
        "model_id": None,
        "model_name": model_name,
        "model_provider": model_provider,
    }


def get_agent_model_config(state, agent_name):
    """
    Get model configuration for a specific agent from the state.
    Falls back to global model configuration if agent-specific config is not available.
    Always returns valid model_name and model_provider values.
    """
    request = state.get("metadata", {}).get("request")
    
    if request and hasattr(request, 'get_agent_model_config'):
        # Get agent-specific model configuration
        model_name, model_provider = request.get_agent_model_config(agent_name)
        # Ensure we have valid values
        if model_name and model_provider:
            return model_name, model_provider.value if hasattr(model_provider, 'value') else str(model_provider)
    
    # Fall back to global configuration (system defaults)
    model_name = state.get("metadata", {}).get("model_name") or "gpt-4.1"
    model_provider = state.get("metadata", {}).get("model_provider") or "OPENAI"
    
    # Convert enum to string if necessary
    if hasattr(model_provider, 'value'):
        model_provider = model_provider.value
    
    return model_name, model_provider
