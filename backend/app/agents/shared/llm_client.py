"""
LLM Client — supports Gemini and VNPT SmartBot.

Provider configurable via:
1. LLM_PROVIDER env var (global default: "gemini" or "smartbot")
2. Per-call `provider` parameter
3. AI Task config in admin panel
"""
import json
import logging
import time
from typing import Any

from app.config import settings

logger = logging.getLogger(__name__)

# ─── Gemini ──────────────────────────────────────────────

DEFAULT_MODEL = "gemini-3.5-flash"

MODEL_MAP = {
    "V Flash": "gemini-3.5-flash",
    "V Swift": "gemini-3.5-flash",
    "V Pro": "gemini-3.8-flash",
    "gemini-3.5-flash-lite": "gemini-3.5-flash-lite",
    "gemini-3.5-flash": "gemini-3.5-flash",
    "gemini-3.8-flash": "gemini-3.8-flash",
    "gemini-2.5-pro": "gemini-2.5-pro",
}


def get_model_name(config_model: str | None) -> str:
    if not config_model:
        return DEFAULT_MODEL
    return MODEL_MAP.get(config_model, DEFAULT_MODEL)


def _call_gemini(
    prompt: str,
    model: str | None = None,
    temperature: float = 0,
    max_tokens: int = 4000,
    response_format: str = "text",
) -> tuple[str, int, int, float]:
    """Call Gemini API. Returns (text, tokens_in, tokens_out, duration)."""
    from google import genai
    from google.genai.types import GenerateContentConfig

    api_key = settings.API_KEY
    if not api_key:
        raise RuntimeError("Gemini API key not found. Set API_KEY in .env")

    client = genai.Client(api_key=api_key)
    model_name = get_model_name(model)

    logger.info(f"[gemini] model={model_name}, prompt_len={len(prompt)}, temp={temperature}")
    t0 = time.time()

    from google.genai.types import ThinkingConfig

    config = GenerateContentConfig(
        temperature=temperature,
        max_output_tokens=max_tokens,
        thinking_config=ThinkingConfig(thinking_budget=0),
    )
    if response_format == "json":
        config.response_mime_type = "application/json"

    response = client.models.generate_content(
        model=model_name,
        contents=prompt,
        config=config,
    )
    duration = time.time() - t0

    text = response.text or ""
    usage = response.usage_metadata
    tokens_in = usage.prompt_token_count
    tokens_out = usage.candidates_token_count

    logger.info(f"[gemini] tokens_in={tokens_in}, tokens_out={tokens_out}, {duration:.1f}s")
    if tokens_out < 50:
        logger.warning(f"[gemini] Short response ({tokens_out} tokens): {text!r}")
    return text, tokens_in, tokens_out, duration


# ─── VNPT SmartBot ───────────────────────────────────────

def _call_smartbot(
    prompt: str,
    temperature: float = 0,
    max_tokens: int = 4000,
) -> tuple[str, int, int, float]:
    """Call VNPT SmartBot API. Returns (text, tokens_in, tokens_out, duration)."""
    import requests

    if not settings.SMARTBOT_ACCESS_TOKEN or not settings.SMARTBOT_BOT_ID:
        raise RuntimeError("SmartBot credentials not found. Set SMARTBOT_ACCESS_TOKEN and SMARTBOT_BOT_ID in .env")

    headers = {
        "Authorization": f"Bearer {settings.SMARTBOT_ACCESS_TOKEN}",
        "Content-Type": "application/json",
    }
    if settings.SMARTBOT_TOKEN_ID:
        headers["Token-id"] = settings.SMARTBOT_TOKEN_ID
    if settings.SMARTBOT_TOKEN_KEY:
        headers["Token-key"] = settings.SMARTBOT_TOKEN_KEY

    payload = {
        "bot_id": settings.SMARTBOT_BOT_ID,
        "sender_id": "bidfusion",
        "text": prompt,
        "input_channel": "livechat",
        "session_id": f"bf-{int(time.time())}",
        "metadata": {"button_variables": []},
    }

    logger.info(f"[smartbot] prompt_len={len(prompt)}")
    t0 = time.time()

    resp = requests.post(settings.SMARTBOT_URL, json=payload, headers=headers, timeout=90)
    duration = time.time() - t0

    if resp.status_code != 200:
        raise RuntimeError(f"SmartBot API error {resp.status_code}: {resp.text[:200]}")

    # Parse SSE response: "data:{json}\n\n"
    result_text = ""
    tokens_in = 0
    tokens_out = 0
    model_name = "smartbot"

    for line in resp.text.strip().split("\n"):
        line = line.strip()
        if not line.startswith("data:"):
            continue
        try:
            event = json.loads(line[5:])
            cards = event.get("object", {}).get("sb", {}).get("card_data", [])
            for card in cards:
                text = card.get("text", "")
                if text.startswith("KQ: "):
                    text = text[4:]
                if text and card.get("type") != "chuyen_gdv":
                    result_text += text + "\n"

            usage = event.get("object", {}).get("sb", {}).get("genai_usage", {}).get("summary", {})
            if usage:
                tokens_in = usage.get("prompt_tokens", 0)
                tokens_out = usage.get("completion_tokens", 0)

            steps = event.get("object", {}).get("sb", {}).get("genai_usage", {}).get("steps", [])
            if steps:
                model_name = steps[0].get("model", "smartbot")
        except json.JSONDecodeError:
            pass

    result_text = result_text.strip()
    logger.info(f"[smartbot] model={model_name}, tokens_in={tokens_in}, tokens_out={tokens_out}, {duration:.1f}s")
    return result_text, tokens_in, tokens_out, duration


# ─── Unified interface ───────────────────────────────────

def _resolve_provider(provider: str | None, step: str | None = None) -> str:
    """Resolve which provider to use.

    Priority: explicit provider param > per-step config > global default.
    """
    if provider and provider in ("gemini", "smartbot"):
        return provider
    if step:
        from app.api.v1.monitoring import get_step_provider
        return get_step_provider(step)
    return settings.LLM_PROVIDER or "gemini"


def call_llm(
    prompt: str,
    model: str | None = None,
    system_prompt: str | None = None,
    temperature: float = 0,
    max_tokens: int = 4000,
    response_format: str = "text",
    provider: str | None = None,
    step: str | None = None,
) -> str:
    """
    Call LLM with prompt. Returns text response.

    Args:
        provider: "gemini" or "smartbot". Explicit override.
        step: Pipeline step name (e.g. "match_evidence"). Uses per-step config.
    """
    # Build full prompt
    full_prompt = ""
    if system_prompt:
        full_prompt += f"{system_prompt}\n\n"
    full_prompt += prompt
    if response_format == "json":
        full_prompt += "\n\nTrả về JSON thuần, không markdown code block."

    resolved = _resolve_provider(provider, step)

    # Resolve model + max_tokens from step config
    effective_model = model
    effective_max_tokens = max_tokens
    if step:
        from app.api.v1.monitoring import get_step_model, get_step_max_tokens
        if not effective_model:
            effective_model = get_step_model(step)
        effective_max_tokens = get_step_max_tokens(step)

    if resolved == "smartbot":
        text, tokens_in, tokens_out, duration = _call_smartbot(full_prompt, temperature, effective_max_tokens)
        model_label = "smartbot"
    else:
        text, tokens_in, tokens_out, duration = _call_gemini(full_prompt, effective_model, temperature, effective_max_tokens, response_format)
        model_label = get_model_name(effective_model)

    # Track cost
    from app.agents.shared.cost_tracker import get_tracker
    get_tracker().log_llm(model_label, tokens_in, tokens_out, duration, detail=f"provider={resolved}")

    return text


def call_llm_json(
    prompt: str,
    model: str | None = None,
    system_prompt: str | None = None,
    temperature: float = 0,
    max_tokens: int = 4000,
    provider: str | None = None,
    step: str | None = None,
) -> Any:
    """Call LLM and parse response as JSON."""
    text = call_llm(
        prompt=prompt,
        model=model,
        system_prompt=system_prompt,
        temperature=temperature,
        max_tokens=max_tokens,
        response_format="json",
        provider=provider,
        step=step,
    )

    # Debug: log raw response when suspiciously short
    text = text.strip()
    if len(text) < 50:
        logger.warning(f"[llm_client] Short LLM response ({len(text)} chars): {text!r}")
    if text.startswith("```"):
        lines = text.split("\n")
        if lines[0].strip().startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()

    # Try to parse JSON with progressive repair
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Extract JSON substring
    start_obj = text.find("{")
    start_arr = text.find("[")
    if start_obj == -1 and start_arr == -1:
        raise json.JSONDecodeError("No JSON found", text, 0)
    start = min(s for s in [start_obj, start_arr] if s >= 0)
    end_char = "}" if text[start] == "{" else "]"
    end = text.rfind(end_char)
    if end <= start:
        raise json.JSONDecodeError("No closing bracket", text, start)

    json_str = text[start:end + 1]
    try:
        return json.loads(json_str)
    except json.JSONDecodeError:
        pass

    # Repair: fix common LLM JSON issues
    repaired = _repair_json(json_str)
    try:
        return json.loads(repaired)
    except json.JSONDecodeError as e:
        logger.warning(f"[llm_client] JSON repair failed: {e}. Raw: {json_str[:200]}...")
        raise


def _repair_json(text: str) -> str:
    """Attempt to fix common malformed JSON from LLM output."""
    import re
    s = text
    # Fix trailing commas before } or ]
    s = re.sub(r',\s*([}\]])', r'\1', s)
    # Fix unescaped newlines inside strings
    s = re.sub(r'(?<=": ")(.*?)(?=")', lambda m: m.group(0).replace('\n', '\\n'), s, flags=re.DOTALL)
    # Fix truncated JSON — try to close open brackets
    open_braces = s.count('{') - s.count('}')
    open_brackets = s.count('[') - s.count(']')
    if open_braces > 0 or open_brackets > 0:
        # Truncate to last complete item
        last_complete = max(s.rfind('},'), s.rfind('}]'), s.rfind('"]'))
        if last_complete > 0:
            s = s[:last_complete + 1]
            # Close remaining brackets
            s += ']' * (s.count('[') - s.count(']'))
            s += '}' * (s.count('{') - s.count('}'))
    return s
