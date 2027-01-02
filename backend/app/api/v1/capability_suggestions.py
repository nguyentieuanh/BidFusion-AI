"""
API routes for AI-suggested capabilities.
Admin can list, approve (with optional edits), or reject suggestions.
"""
import logging
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter
from pydantic import BaseModel

from app.core.exceptions import BadRequestException, NotFoundException
from app.dal.capability_suggestion_dal import CapabilitySuggestionDAL
from app.dal.capability_event_dal import CapabilityEventDAL
from app.dependencies import CurrentUser, DBSession

logger = logging.getLogger(__name__)

router = APIRouter()


class SuggestionResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: uuid.UUID
    company_id: uuid.UUID
    capability_type: str
    status: str
    suggested_data: dict
    summary: str
    confidence: float
    source_activity_id: uuid.UUID | None
    source_tender_id: uuid.UUID | None
    source_event_id: uuid.UUID | None
    evidence_text: str | None
    document_type: str | None
    approved_capability_id: uuid.UUID | None
    reviewed_by: uuid.UUID | None
    review_note: str | None
    created_at: datetime
    updated_at: datetime


class ApproveRequest(BaseModel):
    suggested_data: dict | None = None  # Admin can override AI-extracted data
    review_note: str | None = None


class RejectRequest(BaseModel):
    review_note: str | None = None


@router.get("/{company_id}/suggestions", response_model=list[SuggestionResponse])
async def list_suggestions(
    company_id: uuid.UUID,
    session: DBSession,
    current_user: CurrentUser,
    status: str | None = None,
) -> list[SuggestionResponse]:
    dal = CapabilitySuggestionDAL(session)
    items = await dal.get_by_company(company_id, status=status)
    return [SuggestionResponse.model_validate(s) for s in items]


@router.get("/{company_id}/suggestions/count")
async def count_pending(
    company_id: uuid.UUID,
    session: DBSession,
    current_user: CurrentUser,
) -> dict:
    dal = CapabilitySuggestionDAL(session)
    count = await dal.count_pending(company_id)
    return {"pending": count}


@router.post("/{company_id}/suggestions/{suggestion_id}/approve", response_model=SuggestionResponse)
async def approve_suggestion(
    company_id: uuid.UUID,
    suggestion_id: uuid.UUID,
    data: ApproveRequest,
    session: DBSession,
    current_user: CurrentUser,
) -> SuggestionResponse:
    """Approve a suggestion → create real capability record."""
    dal = CapabilitySuggestionDAL(session)
    suggestion = await dal.get_by_id(suggestion_id)
    if not suggestion or suggestion.company_id != company_id:
        raise NotFoundException("Đề xuất không tồn tại")
    if suggestion.status != "pending":
        raise BadRequestException(f"Đề xuất đã được xử lý ({suggestion.status})")

    # Use admin-edited data or original AI data
    cap_data = data.suggested_data or suggestion.suggested_data

    # Types with DB tables vs supplementary types (embed-only)
    SUPPLEMENTARY_TYPES = {"guarantee", "legal", "declaration"}
    new_item_id = None

    if suggestion.capability_type in SUPPLEMENTARY_TYPES:
        # No DB table — sync to Qdrant via qdrant_sync
        from app.agents.shared.qdrant_sync import sync_single_background
        sync_single_background(str(company_id), "suggestions", str(suggestion_id), "upsert")
    else:
        # Standard types — create real capability record
        from app.api.v1.capability_items import KINDS, _parse
        kind = _type_to_kind(suggestion.capability_type)
        if kind not in KINDS:
            raise BadRequestException(f"Loại năng lực không hợp lệ: {suggestion.capability_type}")

        dal_cls, schema = KINDS[kind]
        cap_dal = dal_cls(session)
        new_item = await cap_dal.create(company_id=company_id, **_parse(schema, cap_data))
        new_item_id = new_item.id
        # Sync new record to Qdrant
        from app.agents.shared.qdrant_sync import sync_single_background
        sync_single_background(str(company_id), kind, str(new_item.id), "upsert")

    # Update suggestion status
    await dal.update(
        suggestion_id,
        status="approved",
        suggested_data=cap_data,
        approved_capability_id=new_item_id,
        reviewed_by=current_user.id,
        review_note=data.review_note,
    )

    # Log capability event
    event_dal = CapabilityEventDAL(session)
    await event_dal.create(
        company_id=company_id,
        event_type=f"{suggestion.capability_type}_added",
        category=suggestion.capability_type,
        description=f"Duyệt đề xuất AI: {suggestion.summary}",
        source="ai_suggestion_approved",
        source_tender_id=suggestion.source_tender_id,
        source_activity_id=suggestion.source_activity_id,
        evidence_summary={
            "suggestion_id": str(suggestion_id),
            "capability_id": str(new_item_id) if new_item_id else None,
            "confidence": suggestion.confidence,
        },
    )

    # Invalidate embedding cache so next pipeline re-indexes with new capability
    try:
        from app.core.embedding_cache import invalidate
        await invalidate(str(company_id))
    except Exception as e:
        logger.warning(f"Cache invalidation failed: {e}")

    await session.commit()

    # Refresh to get updated fields
    updated = await dal.get_by_id(suggestion_id)
    return SuggestionResponse.model_validate(updated)


@router.post("/{company_id}/suggestions/{suggestion_id}/reject", response_model=SuggestionResponse)
async def reject_suggestion(
    company_id: uuid.UUID,
    suggestion_id: uuid.UUID,
    data: RejectRequest,
    session: DBSession,
    current_user: CurrentUser,
) -> SuggestionResponse:
    dal = CapabilitySuggestionDAL(session)
    suggestion = await dal.get_by_id(suggestion_id)
    if not suggestion or suggestion.company_id != company_id:
        raise NotFoundException("Đề xuất không tồn tại")
    if suggestion.status != "pending":
        raise BadRequestException(f"Đề xuất đã được xử lý ({suggestion.status})")

    await dal.update(
        suggestion_id,
        status="rejected",
        reviewed_by=current_user.id,
        review_note=data.review_note,
    )
    await session.commit()

    # Soft-delete from Qdrant if was previously approved/embedded
    from app.agents.shared.qdrant_sync import sync_single_background
    sync_single_background(str(company_id), "suggestions", str(suggestion_id), "delete")

    updated = await dal.get_by_id(suggestion_id)
    return SuggestionResponse.model_validate(updated)


def _type_to_kind(capability_type: str) -> str:
    """Map capability_type (singular) to API kind (plural table name)."""
    mapping = {
        "contract": "contracts",
        "personnel": "personnel",
        "financial": "financials",
        "certification": "certifications",
        "equipment": "equipment",
        "partner": "partners",
    }
    return mapping.get(capability_type, capability_type)
