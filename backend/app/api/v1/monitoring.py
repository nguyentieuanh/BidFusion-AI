"""
API Cost Monitoring + LLM Provider Config.
Dashboard data for admin.
"""
import uuid
from datetime import datetime

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import text

from app.config import settings
from app.dependencies import AdminUser, DBSession

router = APIRouter()


@router.get("/cost-summary")
async def get_cost_summary(session: DBSession, admin: AdminUser) -> dict:
    """Aggregate AI costs across all analyzed tenders."""
    result = await session.execute(text("""
        SELECT
            count(*) as total_analyzed,
            sum((ai_analysis_result->'cost'->>'total_calls')::int) as total_calls,
            sum((ai_analysis_result->'cost'->>'total_tokens')::int) as total_tokens,
            sum((ai_analysis_result->'cost'->>'total_cost_usd')::float) as total_cost_usd,
            avg((ai_analysis_result->'cost'->>'elapsed_s')::float) as avg_elapsed_s,
            avg((ai_analysis_result->'cost'->>'total_cost_usd')::float) as avg_cost_per_tender
        FROM tenders
        WHERE ai_analysis_result IS NOT NULL
          AND ai_analysis_result->>'status' = 'completed'
    """))
    row = result.fetchone()
    if not row:
        return {"total_analyzed": 0}

    return {
        "total_analyzed": row[0] or 0,
        "total_calls": row[1] or 0,
        "total_tokens": row[2] or 0,
        "total_cost_usd": round(row[3] or 0, 4),
        "avg_elapsed_s": round(row[4] or 0, 1),
        "avg_cost_per_tender": round(row[5] or 0, 4),
    }


@router.get("/cost-by-tender")
async def get_cost_by_tender(session: DBSession, admin: AdminUser) -> list[dict]:
    """Cost breakdown per tender."""
    result = await session.execute(text("""
        SELECT
            id, tender_code, title,
            (ai_analysis_result->'cost'->>'total_calls')::int as calls,
            (ai_analysis_result->'cost'->>'total_tokens')::int as tokens,
            (ai_analysis_result->'cost'->>'total_cost_usd')::float as cost_usd,
            (ai_analysis_result->'cost'->>'elapsed_s')::float as elapsed_s,
            updated_at
        FROM tenders
        WHERE ai_analysis_result IS NOT NULL
          AND ai_analysis_result->>'status' = 'completed'
        ORDER BY updated_at DESC
        LIMIT 50
    """))

    return [
        {
            "id": str(row[0]),
            "tender_code": row[1],
            "title": row[2][:60] if row[2] else "",
            "calls": row[3] or 0,
            "tokens": row[4] or 0,
            "cost_usd": round(row[5] or 0, 4),
            "elapsed_s": round(row[6] or 0, 1),
            "analyzed_at": row[7].isoformat() if row[7] else None,
        }
        for row in result.fetchall()
    ]


@router.get("/activity-summary")
async def get_activity_summary(session: DBSession, admin: AdminUser) -> dict:
    """Activity completion stats across all tenders."""
    result = await session.execute(text("""
        SELECT
            count(*) as total,
            count(*) FILTER (WHERE status = 'DONE') as done,
            count(*) FILTER (WHERE status = 'TODO') as todo,
            count(*) FILTER (WHERE status = 'IN_PROGRESS') as in_progress,
            count(*) FILTER (WHERE status = 'BLOCKED') as blocked,
            count(DISTINCT tender_id) as tenders_with_activities
        FROM tender_activities a
        WHERE NOT EXISTS (
            SELECT 1 FROM tender_deletions d
            WHERE d.restored_at IS NULL AND d.superseded_at IS NULL AND d.tender_id = a.tender_id
              AND (d.activity_id = a.id OR d.requirement_id = a.requirement_id)
        )
    """))
    row = result.fetchone()
    if not row:
        return {"total": 0}

    return {
        "total": row[0],
        "done": row[1],
        "todo": row[2],
        "in_progress": row[3],
        "blocked": row[4],
        "tenders_with_activities": row[5],
        "completion_rate": round(row[1] / row[0] * 100, 1) if row[0] else 0,
    }


PIPELINE_STEPS = {
    "extract_toc": {"label": "Trích xuất mục lục", "supports": ["gemini", "smartbot"], "default_model": "V Flash", "default_max_tokens": 32000},
    "extract_requirements": {"label": "Trích xuất tiêu chí", "supports": ["gemini"], "default_model": "V Pro", "default_max_tokens": 32000},
    "classify_requirements": {"label": "Phân loại tiêu chí", "supports": ["smartbot"], "default_model": None, "default_max_tokens": 2000},
    "match_evidence": {"label": "Đối chiếu từng tiêu chí", "supports": ["gemini", "smartbot"], "default_model": "V Flash", "default_max_tokens": 4000},
    "calculate_win": {"label": "Đánh giá điều kiện dự thầu", "supports": ["gemini", "smartbot"], "default_model": "V Flash", "default_max_tokens": 4000},
    "reevaluate": {"label": "Đánh giá lại", "supports": ["gemini", "smartbot"], "default_model": "V Flash", "default_max_tokens": 4000},
}

# Default per-step providers
_step_providers: dict[str, str] = {
    "extract_toc": "smartbot",
    "extract_requirements": "gemini",
    "classify_requirements": "smartbot",
    "match_evidence": "smartbot",
    "calculate_win": "smartbot",
    "reevaluate": "smartbot",
}

# Per-step overrides
_step_models: dict[str, str] = {}
_step_max_tokens: dict[str, int] = {}


def get_step_provider(step: str) -> str:
    return _step_providers.get(step, settings.LLM_PROVIDER or "gemini")


def get_step_model(step: str) -> str | None:
    return _step_models.get(step, PIPELINE_STEPS.get(step, {}).get("default_model"))


def get_step_max_tokens(step: str) -> int:
    default = PIPELINE_STEPS.get(step, {}).get("default_max_tokens", 4000)
    return _step_max_tokens.get(step, default)


@router.get("/llm-provider")
async def get_llm_provider(admin: AdminUser) -> dict:
    """Get current LLM provider config per step."""
    default = settings.LLM_PROVIDER or "gemini"
    from app.agents.shared.llm_client import MODEL_MAP
    steps = {}
    for step_key, step_info in PIPELINE_STEPS.items():
        model_alias = _step_models.get(step_key, step_info.get("default_model", "V Flash"))
        steps[step_key] = {
            "label": step_info["label"],
            "provider": _step_providers.get(step_key, default),
            "supports": step_info["supports"],
            "model_alias": model_alias,
            "model_name": MODEL_MAP.get(model_alias, model_alias),
            "max_tokens": _step_max_tokens.get(step_key, step_info.get("default_max_tokens", 4000)),
        }

    return {
        "default_provider": default,
        "gemini_configured": bool(settings.API_KEY),
        "smartbot_configured": bool(settings.SMARTBOT_ACCESS_TOKEN and settings.SMARTBOT_BOT_ID),
        "smartbot_context_limit": "~30K chars (~8K tokens)",
        "gemini_context_limit": "1M tokens",
        "steps": steps,
    }


class LLMStepUpdate(BaseModel):
    step: str
    provider: str  # "gemini" or "smartbot"


@router.post("/llm-provider")
async def set_step_provider(data: LLMStepUpdate, admin: AdminUser) -> dict:
    """Set provider for a specific pipeline step."""
    if data.provider not in ("gemini", "smartbot"):
        return {"error": "Provider must be 'gemini' or 'smartbot'"}

    if data.step not in PIPELINE_STEPS:
        return {"error": f"Step '{data.step}' không tồn tại"}

    if data.provider not in PIPELINE_STEPS[data.step]["supports"]:
        return {"error": f"Step '{data.step}' không hỗ trợ {data.provider}"}

    if data.provider == "smartbot" and not (settings.SMARTBOT_ACCESS_TOKEN and settings.SMARTBOT_BOT_ID):
        return {"error": "SmartBot chưa cấu hình"}

    if data.provider == "gemini" and not settings.API_KEY:
        return {"error": "Gemini chưa cấu hình"}

    _step_providers[data.step] = data.provider
    return {
        "message": f"Đã chuyển {data.step} sang {data.provider}",
        "step": data.step,
        "provider": data.provider,
    }


class LLMStepModelUpdate(BaseModel):
    step: str
    model_alias: str | None = None
    max_tokens: int | None = None


@router.post("/llm-provider/model")
async def set_step_model(data: LLMStepModelUpdate, admin: AdminUser) -> dict:
    """Set model alias and/or max_tokens for a step."""
    if data.step not in PIPELINE_STEPS:
        return {"error": f"Step '{data.step}' không tồn tại"}
    if data.model_alias:
        _step_models[data.step] = data.model_alias
    if data.max_tokens is not None and data.max_tokens > 0:
        _step_max_tokens[data.step] = data.max_tokens
    from app.agents.shared.llm_client import MODEL_MAP
    alias = _step_models.get(data.step, PIPELINE_STEPS[data.step].get("default_model", "V Flash"))
    return {
        "step": data.step,
        "model_alias": alias,
        "model_name": MODEL_MAP.get(alias, alias),
        "max_tokens": _step_max_tokens.get(data.step, PIPELINE_STEPS[data.step].get("default_max_tokens", 4000)),
    }


@router.get("/embedding")
async def get_embedding_config(admin: AdminUser) -> dict:
    """Get current embedding model config."""
    from app.agents.shared.rag_indexer import EMBED_MODEL, EMBED_DIM
    return {"model": EMBED_MODEL, "dimensions": EMBED_DIM, "provider": "gemini"}


@router.post("/embedding/test")
async def test_embedding(admin: AdminUser) -> dict:
    """Test embedding model."""
    import time
    try:
        from google import genai
        client = genai.Client(api_key=settings.API_KEY)
        t0 = time.time()
        result = client.models.embed_content(
            model="gemini-embedding-001",
            contents="Test embedding connection",
        )
        duration = round(time.time() - t0, 2)
        dim = len(result.embeddings[0].values)
        return {"success": True, "model": "gemini-embedding-001", "dimensions": dim, "duration_s": duration}
    except Exception as e:
        return {"success": False, "error": str(e)[:200]}


class LLMDefaultUpdate(BaseModel):
    provider: str


@router.post("/llm-provider/default")
async def set_default_provider(data: LLMDefaultUpdate, admin: AdminUser) -> dict:
    """Set default provider for all steps (steps without explicit override use this)."""
    if data.provider not in ("gemini", "smartbot"):
        return {"error": "Provider must be 'gemini' or 'smartbot'"}
    settings.LLM_PROVIDER = data.provider
    # Clear per-step overrides that match the new default
    for step in list(_step_providers.keys()):
        if _step_providers[step] == data.provider:
            del _step_providers[step]
    return {"message": f"Mặc định: {data.provider}", "provider": data.provider}


# ─── Gemini Model Config ──────────────────────────────────

@router.get("/gemini-models")
async def get_gemini_models(admin: AdminUser) -> dict:
    """Get current Gemini model config + available models."""
    from app.agents.shared.llm_client import MODEL_MAP, DEFAULT_MODEL
    try:
        from google import genai
        client = genai.Client(api_key=settings.API_KEY)
        available = []
        for m in client.models.list():
            name = m.name.replace("models/", "")
            if "flash" in name or "pro" in name:
                available.append({
                    "name": name,
                    "input_tokens": getattr(m, "input_token_limit", None),
                    "output_tokens": getattr(m, "output_token_limit", None),
                })
    except Exception as e:
        available = [{"name": "Error listing models", "error": str(e)}]

    return {
        "current_mapping": MODEL_MAP,
        "default_model": DEFAULT_MODEL,
        "available_models": sorted(available, key=lambda x: x["name"]),
    }


class GeminiModelUpdate(BaseModel):
    alias: str  # "V Flash", "V Swift", "V Pro"
    model_name: str  # "gemini-3.8-flash", etc.


@router.post("/gemini-models")
async def set_gemini_model(data: GeminiModelUpdate, admin: AdminUser) -> dict:
    """Change which Gemini model an alias maps to."""
    from app.agents.shared.llm_client import MODEL_MAP
    if data.alias not in MODEL_MAP:
        return {"error": f"Alias '{data.alias}' không tồn tại. Có: {list(MODEL_MAP.keys())}"}
    MODEL_MAP[data.alias] = data.model_name
    MODEL_MAP[data.model_name] = data.model_name  # Also map direct name
    return {"message": f"{data.alias} → {data.model_name}", "mapping": MODEL_MAP}


class GeminiTestRequest(BaseModel):
    model_name: str


@router.post("/gemini-models/test")
async def test_gemini_model(data: GeminiTestRequest, admin: AdminUser) -> dict:
    """Test a Gemini model with a simple prompt."""
    import time
    try:
        from google import genai
        from google.genai.types import GenerateContentConfig
        client = genai.Client(api_key=settings.API_KEY)
        t0 = time.time()
        response = client.models.generate_content(
            model=data.model_name,
            contents="Trả lời đúng 1 từ: Xin chào",
            config=GenerateContentConfig(temperature=0, max_output_tokens=50),
        )
        duration = round(time.time() - t0, 2)
        usage = response.usage_metadata
        return {
            "success": True,
            "model": data.model_name,
            "response": (response.text or "")[:100],
            "tokens_in": usage.prompt_token_count,
            "tokens_out": usage.candidates_token_count,
            "duration_s": duration,
        }
    except Exception as e:
        return {"success": False, "model": data.model_name, "error": str(e)[:200]}
