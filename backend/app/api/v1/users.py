import uuid

from fastapi import APIRouter, Query

from app.dependencies import AdminUser, DBSession
from app.schemas.common import MessageResponse
from app.schemas.user import UserResponse
from app.services.auth_service import AuthService
from app.services.user_service import UserService

router = APIRouter()


@router.get("", response_model=list[UserResponse])
async def list_users(
    session: DBSession,
    admin: AdminUser,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
) -> list[UserResponse]:
    service = UserService(session)
    offset = (page - 1) * page_size
    users = await service.list_users(offset=offset, limit=page_size)
    return [UserResponse.model_validate(u) for u in users]


@router.get("/pending", response_model=list[UserResponse])
async def list_pending_users(
    session: DBSession,
    admin: AdminUser,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
) -> list[UserResponse]:
    service = UserService(session)
    offset = (page - 1) * page_size
    users = await service.list_pending_users(offset=offset, limit=page_size)
    return [UserResponse.model_validate(u) for u in users]


@router.post("/{user_id}/approve", response_model=UserResponse)
async def approve_user(
    user_id: uuid.UUID, session: DBSession, admin: AdminUser
) -> UserResponse:
    service = AuthService(session)
    user = await service.approve_user(user_id)
    return UserResponse.model_validate(user)


@router.post("/{user_id}/reject", response_model=UserResponse)
async def reject_user(
    user_id: uuid.UUID, session: DBSession, admin: AdminUser
) -> UserResponse:
    service = AuthService(session)
    user = await service.reject_user(user_id)
    return UserResponse.model_validate(user)


@router.post("/{user_id}/deactivate", response_model=UserResponse)
async def deactivate_user(
    user_id: uuid.UUID, session: DBSession, admin: AdminUser
) -> UserResponse:
    service = AuthService(session)
    user = await service.deactivate_user(user_id)
    return UserResponse.model_validate(user)
