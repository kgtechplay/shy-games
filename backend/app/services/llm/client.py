from functools import lru_cache

from openai import OpenAI

from app.core.config import get_settings

# GPT-5 and GPT-6 are reasoning models. While they reason, they reject a custom
# temperature. Quality is controlled with reasoning_effort instead.
_REASONING_MODEL_PREFIXES = ("gpt-5", "gpt-6", "o1", "o3", "o4")
_ALLOWED_REASONING_EFFORTS = {"none", "minimal", "low", "medium", "high", "xhigh", "max"}


@lru_cache
def get_openai_client() -> OpenAI:
    settings = get_settings()
    return OpenAI(api_key=settings.openai_api_key, timeout=settings.llm_timeout_seconds)


def uses_reasoning_model(model: str | None = None) -> bool:
    name = (model or get_settings().openai_model).strip().lower()
    return name.startswith(_REASONING_MODEL_PREFIXES)


def completion_parameters() -> dict[str, str]:
    """Extra Chat Completions parameters for the configured model.

    Reasoning models get reasoning_effort and no temperature. Older chat models
    keep their default sampling and receive no extra parameters.
    """
    settings = get_settings()
    if not uses_reasoning_model(settings.openai_model):
        return {}

    effort = settings.openai_reasoning_effort.strip().lower() or "medium"
    if effort not in _ALLOWED_REASONING_EFFORTS:
        effort = "medium"
    return {"reasoning_effort": effort}
