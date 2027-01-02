"""Xoá mềm và khôi phục tiêu chí / việc cần làm (chỉ ADMIN được thay đổi)."""
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field, JsonValue, model_validator

from app.agents.shared.visibility import refresh_scores
from app.api.v1.activities import ActivityResponse
from app.core.exceptions import BadRequestException, NotFoundException
from app.dal.activity_dal import ActivityDAL
from app.dal.tender_dal import TenderDAL
from app.dal.tender_deletion_dal import TenderDeletionDAL
from app.dependencies import AdminUser, CurrentUser, DBSession
from app.models.tender import Tender
from app.models.user import User

router = APIRouter()


class DeletionCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    requirement_id: str | None = None
    activity_id: uuid.UUID | None = None
    reason: str = Field(min_length=1, max_length=1000)

    @model_validator(mode="after")
    def exactly_one_target(self) -> "DeletionCreate":
        if (self.requirement_id is None) == (self.activity_id is None):
            raise ValueError("Cần đúng một trong requirement_id hoặc activity_id")
        return self


class DeletionResponse(BaseModel):
    """Mục đang bị xoá, kèm nội dung mà mỗi tab hiển thị."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    requirement_id: str | None
    activity_id: uuid.UUID | None
    label: str
    reason: str
    deleted_by_name: str
    created_at: datetime
    # Nội dung nguyên trạng từ kết quả phân tích (tab Bóc tách AI và Đối chiếu)
    requirement: dict[str, JsonValue] | None = None
    matching: dict[str, JsonValue] | None = None
    activities: list[ActivityResponse] = []


async def _get_tender(session: DBSession, tender_id: uuid.UUID, user: User) -> Tender:
    tender = await TenderDAL(session).get_by_id(tender_id)
    if not tender or (user.company_id and tender.company_id != user.company_id):
        raise NotFoundException("Gói thầu không tồn tại")
    return tender


async def _apply_visibility(session: DBSession, tender: Tender) -> None:
    """Tính lại số liệu sau khi xoá/khôi phục. Mô tả do AI viết không được tạo lại."""
    if not isinstance(tender.ai_analysis_result, dict) or not tender.ai_analysis_result.get("matching"):
        return
    hidden = await TenderDeletionDAL(session).hidden_requirement_ids(tender.id)
    analysis = {**tender.ai_analysis_result, "matching": {**tender.ai_analysis_result["matching"]}}
    tender.win_probability = refresh_scores(analysis, hidden)
    analysis["description_stale"] = True
    tender.ai_analysis_result = analysis


@router.get("/{tender_id}/deletions", response_model=list[DeletionResponse])
async def list_deletions(
    tender_id: uuid.UUID, session: DBSession, current_user: CurrentUser,
) -> list[DeletionResponse]:
    tender = await _get_tender(session, tender_id, current_user)
    analysis = tender.ai_analysis_result if isinstance(tender.ai_analysis_result, dict) else {}
    requirements = {r.get("id"): r for r in analysis.get("requirements") or []}
    matching = {
        r.get("requirement_id"): r for r in (analysis.get("matching") or {}).get("matching_results") or []
    }
    activities = await ActivityDAL(session).get_by_tender(tender_id)

    responses: list[DeletionResponse] = []
    for row in await TenderDeletionDAL(session).active(tender_id):
        response = DeletionResponse.model_validate(row)
        if row.requirement_id:
            response.requirement = requirements.get(row.requirement_id)
            response.matching = matching.get(row.requirement_id)
        response.activities = [
            ActivityResponse.model_validate(a) for a in activities
            if a.id == row.activity_id or (row.requirement_id and a.requirement_id == row.requirement_id)
        ]
        responses.append(response)
    return responses


@router.post("/{tender_id}/deletions", response_model=DeletionResponse, status_code=201)
async def create_deletion(
    tender_id: uuid.UUID, data: DeletionCreate, session: DBSession, admin: AdminUser,
) -> DeletionResponse:
    tender = await _get_tender(session, tender_id, admin)
    dal = TenderDeletionDAL(session)
    if any(
        d.requirement_id == data.requirement_id and d.activity_id == data.activity_id
        for d in await dal.active(tender_id)
    ):
        raise BadRequestException("Mục này đã được xoá")

    if data.requirement_id:
        analysis = tender.ai_analysis_result if isinstance(tender.ai_analysis_result, dict) else {}
        found = next((r for r in analysis.get("requirements") or [] if r.get("id") == data.requirement_id), None)
        label = f"{data.requirement_id}: {found.get('raw_text', '')}" if found else data.requirement_id
        if not found:
            activities = await ActivityDAL(session).get_by_tender(tender_id)
            if not any(a.requirement_id == data.requirement_id for a in activities):
                raise NotFoundException("Tiêu chí không tồn tại")
    else:
        activity = await ActivityDAL(session).get_by_id(data.activity_id)
        if not activity or activity.tender_id != tender_id or activity.requirement_id:
            raise NotFoundException("Công việc không tồn tại")
        label = activity.title

    row = await dal.create(
        tender_id=tender_id,
        requirement_id=data.requirement_id,
        activity_id=data.activity_id,
        label=label[:300],
        reason=data.reason,
        deleted_by_id=admin.id,
        deleted_by_name=admin.full_name or admin.email,
    )
    await _apply_visibility(session, tender)
    await session.commit()
    return DeletionResponse.model_validate(row)


@router.post("/{tender_id}/deletions/{deletion_id}/restore", status_code=204)
async def restore_deletion(
    tender_id: uuid.UUID, deletion_id: uuid.UUID, session: DBSession, admin: AdminUser,
) -> None:
    tender = await _get_tender(session, tender_id, admin)
    dal = TenderDeletionDAL(session)
    row = await dal.get_by_id(deletion_id)
    if not row or row.tender_id != tender_id or row.restored_at or row.superseded_at:
        raise NotFoundException("Không có mục để khôi phục")

    # Bản ghi được giữ lại trong DB làm nhật ký, chỉ không còn hiển thị
    await dal.update(
        deletion_id,
        restored_at=datetime.now(timezone.utc),
        restored_by_name=admin.full_name or admin.email,
    )
    await _apply_visibility(session, tender)
    await session.commit()
