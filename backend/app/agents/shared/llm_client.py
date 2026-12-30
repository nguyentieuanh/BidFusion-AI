"""
Gemini LLM Client — configurable via AI Tasks in DB.
Fallback to default prompts if no DB config.
"""
import json
import logging
from typing import Any

from google import genai
from google.genai.types import GenerateContentConfig

from app.config import settings

logger = logging.getLogger(__name__)

# Load API key from .env
_GEMINI_API_KEY: str | None = None


def _get_api_key() -> str:
    global _GEMINI_API_KEY
    if _GEMINI_API_KEY:
        return _GEMINI_API_KEY

    api_key = settings.API_KEY or ""
    if not api_key:
        raise RuntimeError("Gemini API key not found. Set API_KEY in .env")
    _GEMINI_API_KEY = api_key
    return api_key


# Default model
DEFAULT_MODEL = "gemini-3.5-flash-lite"

# Model mapping (VNPT names → Gemini equivalents for dev)
MODEL_MAP = {
    "V Flash": "gemini-3.5-flash-lite",
    "V Swift": "gemini-3.5-flash-lite",
    "V Pro": "gemini-3.5-flash",
    "gemini-3.5-flash-lite": "gemini-3.5-flash-lite",
    "gemini-3.5-flash": "gemini-3.5-flash",
    "gemini-3.8-flash": "gemini-3.8-flash",
}


def get_model_name(config_model: str | None) -> str:
    if not config_model:
        return DEFAULT_MODEL
    return MODEL_MAP.get(config_model, DEFAULT_MODEL)


def call_llm(
    prompt: str,
    model: str | None = None,
    system_prompt: str | None = None,
    temperature: float = 0,
    max_tokens: int = 4000,
    response_format: str = "text",  # "text" or "json"
) -> str:
    """
    Call Gemini LLM with prompt. Returns text response.

    Args:
        prompt: User prompt
        model: Model name (V Flash / V Swift / V Pro or gemini model name)
        system_prompt: System instruction prepended to prompt
        temperature: 0 = deterministic
        max_tokens: Max output tokens
        response_format: "json" adds JSON instruction
    """
    client = genai.Client(api_key=_get_api_key())
    model_name = get_model_name(model)

    # Build full prompt
    full_prompt = ""
    if system_prompt:
        full_prompt += f"{system_prompt}\n\n"
    full_prompt += prompt
    if response_format == "json":
        full_prompt += "\n\nTrả về JSON thuần, không markdown code block."

    logger.info(f"LLM call: model={model_name}, prompt_len={len(full_prompt)}, temp={temperature}")

    import time as _time
    t0 = _time.time()
    response = client.models.generate_content(
        model=model_name,
        contents=full_prompt,
        config=GenerateContentConfig(
            temperature=temperature,
            max_output_tokens=max_tokens,
        ),
    )
    duration = _time.time() - t0

    text = response.text or ""
    usage = response.usage_metadata
    logger.info(
        f"LLM response: tokens_in={usage.prompt_token_count}, "
        f"tokens_out={usage.candidates_token_count}, "
        f"chars={len(text)}, {duration:.1f}s"
    )

    # Track cost
    from app.agents.shared.cost_tracker import get_tracker
    get_tracker().log_llm(
        model_name, usage.prompt_token_count, usage.candidates_token_count,
        duration, detail=f"prompt_len={len(full_prompt)}"
    )

    return text


def call_llm_json(
    prompt: str,
    model: str | None = None,
    system_prompt: str | None = None,
    temperature: float = 0,
    max_tokens: int = 4000,
) -> Any:
    """Call LLM and parse response as JSON."""
    text = call_llm(
        prompt=prompt,
        model=model,
        system_prompt=system_prompt,
        temperature=temperature,
        max_tokens=max_tokens,
        response_format="json",
    )

    # Clean markdown code blocks if present
    text = text.strip()
    if text.startswith("```"):
        # Remove opening ```json and closing ```
        lines = text.split("\n")
        if lines[0].strip().startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()

    # Try to find JSON in the text if direct parse fails
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # Look for first { or [ and last } or ]
        start_obj = text.find("{")
        start_arr = text.find("[")
        if start_obj == -1 and start_arr == -1:
            raise
        start = min(s for s in [start_obj, start_arr] if s >= 0)
        end_char = "}" if text[start] == "{" else "]"
        end = text.rfind(end_char)
        if end <= start:
            raise
        return json.loads(text[start:end + 1])
