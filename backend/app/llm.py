"""LLM access layer. Any OpenAI-compatible endpoint (Groq / Together / Ollama serving Llama 3)."""
import json
import logging
import re
from functools import lru_cache
from typing import TypeVar

from pydantic import BaseModel

from .config import settings

log = logging.getLogger("hackmate.llm")
T = TypeVar("T", bound=BaseModel)


class LLMUnavailable(RuntimeError):
    pass


@lru_cache(maxsize=4)
def _model(temperature: float):
    from langchain_openai import ChatOpenAI

    return ChatOpenAI(
        model=settings.LLM_MODEL,
        api_key=settings.LLM_API_KEY,
        base_url=settings.LLM_BASE_URL,
        temperature=temperature,
        timeout=120,
        max_retries=2,
    )


def _require():
    if not settings.llm_enabled:
        raise LLMUnavailable("LLM_API_KEY not configured")


def _extract_json(text: str) -> dict:
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("No JSON object in model output")
    return json.loads(text[start : end + 1])


def structured(schema: type[T], system: str, user: str, temperature: float = 0.3) -> T:
    """Get a validated pydantic object from the LLM. Tries tool-calling, then JSON mode prompting."""
    _require()
    model = _model(temperature)
    try:
        result = model.with_structured_output(schema).invoke([("system", system), ("human", user)])
        if isinstance(result, schema):
            return result
        return schema.model_validate(result)
    except Exception as exc:  # provider may not support tool calling for this model
        log.warning("Structured output via tool-calling failed (%s); retrying with JSON prompt", exc)
    schema_json = json.dumps(schema.model_json_schema())
    sys2 = f"{system}\n\nRespond ONLY with a JSON object that conforms to this JSON schema:\n{schema_json}"
    raw = model.invoke([("system", sys2), ("human", user)]).content
    return schema.model_validate(_extract_json(raw))


def chat(system: str, messages: list[tuple[str, str]], temperature: float = 0.4) -> str:
    """messages: list of (role, content) with role in {'human','ai'}."""
    _require()
    return _model(temperature).invoke([("system", system), *messages]).content
