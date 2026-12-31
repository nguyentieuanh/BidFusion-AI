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
        FROM tender_activities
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


@router.get("/llm-provider")
async def get_llm_provider(admin: AdminUser) -> dict:
    """Get current LLM provider config."""
    return {
        "provider": settings.LLM_PROVIDER,
        "gemini_configured": bool(settings.API_KEY),
        "smartbot_configured": bool(settings.SMARTBOT_ACCESS_TOKEN and settings.SMARTBOT_BOT_ID),
        "smartbot_context_limit": "~30K chars (~8K tokens)",
        "gemini_context_limit": "1M tokens",
        "recommendation": {
            "extract_toc": "gemini hoặc smartbot (prompt ngắn)",
            "extract_requirements": "gemini only (cần full HSMT, >100K chars)",
            "match_evidence": "gemini hoặc smartbot (prompt ngắn per requirement)",
            "calculate_win": "gemini hoặc smartbot (prompt ngắn)",
            "reevaluate": "gemini hoặc smartbot (prompt ngắn per requirement)",
        },
    }


class LLMProviderUpdate(BaseModel):
    provider: str  # "gemini" or "smartbot"


@router.post("/llm-provider")
async def set_llm_provider(data: LLMProviderUpdate, admin: AdminUser) -> dict:
    """Switch LLM provider at runtime (persists until restart)."""
    if data.provider not in ("gemini", "smartbot"):
        return {"error": "Provider must be 'gemini' or 'smartbot'"}

    if data.provider == "smartbot" and not (settings.SMARTBOT_ACCESS_TOKEN and settings.SMARTBOT_BOT_ID):
        return {"error": "SmartBot chưa cấu hình. Set SMARTBOT_ACCESS_TOKEN và SMARTBOT_BOT_ID trong .env"}

    if data.provider == "gemini" and not settings.API_KEY:
        return {"error": "Gemini chưa cấu hình. Set API_KEY trong .env"}

    settings.LLM_PROVIDER = data.provider
    return {
        "message": f"Đã chuyển sang {data.provider}",
        "provider": data.provider,
    }
