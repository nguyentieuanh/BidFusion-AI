import uuid

from fastapi import APIRouter
from pydantic import BaseModel

from app.core.exceptions import ForbiddenException, NotFoundException
from app.dal.ai_task_dal import AITaskDAL
from app.dependencies import CurrentUser, DBSession

router = APIRouter()


class AITaskCreate(BaseModel):
    name: str
    model_name: str = "V Flash"
    reasoning_mode: str = "Không suy luận"
    instructions: str = ""
    requires_approval: bool = True
    is_active: bool = True


class AITaskUpdate(BaseModel):
    name: str | None = None
    model_name: str | None = None
    reasoning_mode: str | None = None
    instructions: str | None = None
    requires_approval: bool | None = None
    is_active: bool | None = None


class AITaskResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: uuid.UUID
    name: str
    model_name: str | None
    reasoning_mode: str | None
    instructions: str | None
    requires_approval: bool | None
    is_active: bool | None
    company_id: uuid.UUID | None


@router.get("", response_model=list[AITaskResponse])
async def list_ai_tasks(session: DBSession, current_user: CurrentUser) -> list[AITaskResponse]:
    if not current_user.company_id:
        return []
    dal = AITaskDAL(session)
    tasks = await dal.get_by_company(current_user.company_id)
    return [AITaskResponse.model_validate(t) for t in tasks]


@router.post("", response_model=AITaskResponse, status_code=201)
async def create_ai_task(
    data: AITaskCreate, session: DBSession, current_user: CurrentUser
) -> AITaskResponse:
    if not current_user.company_id:
        raise ForbiddenException("Bạn chưa thuộc công ty nào")
    dal = AITaskDAL(session)
    task = await dal.create(
        **data.model_dump(),
        company_id=current_user.company_id,
    )
    await session.commit()
    return AITaskResponse.model_validate(task)


@router.put("/{task_id}", response_model=AITaskResponse)
async def update_ai_task(
    task_id: uuid.UUID, data: AITaskUpdate, session: DBSession, current_user: CurrentUser
) -> AITaskResponse:
    dal = AITaskDAL(session)
    task = await dal.update(task_id, **data.model_dump(exclude_none=True))
    if not task:
        raise NotFoundException("Nhiệm vụ AI không tồn tại")
    await session.commit()
    return AITaskResponse.model_validate(task)


@router.delete("/{task_id}")
async def delete_ai_task(
    task_id: uuid.UUID, session: DBSession, current_user: CurrentUser
) -> dict:
    dal = AITaskDAL(session)
    deleted = await dal.delete(task_id)
    if not deleted:
        raise NotFoundException("Nhiệm vụ AI không tồn tại")
    await session.commit()
    return {"message": "Đã xóa"}
