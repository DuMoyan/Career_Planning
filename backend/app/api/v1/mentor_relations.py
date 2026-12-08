from typing import Annotated

from fastapi import APIRouter, Depends, Header, Request, status

from app.core.dependencies import CurrentUser, current_user
from app.core.errors import ForbiddenError
from app.schemas.mentor_relation import (
    MentorConsentUpdate,
    MentorRelationCreate,
    MentorRelationResponse,
)
from app.schemas.result import Result, success
from app.services.grants import MentorRelationService

router = APIRouter(prefix="/mentor-relations", tags=["导师关系"])


def _service(request: Request) -> MentorRelationService:
    return request.app.state.mentor_relation_service


def _response(item) -> MentorRelationResponse:
    return MentorRelationResponse.model_validate(
        MentorRelationService.snapshot(item)
    )


@router.post("", response_model=Result[MentorRelationResponse], status_code=status.HTTP_201_CREATED)
async def create_relation(
    payload: MentorRelationCreate,
    request: Request,
    user: Annotated[CurrentUser, Depends(current_user)],
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> Result[MentorRelationResponse]:
    if user.role_code not in {"system_admin", "admin", "employment_admin"}:
        raise ForbiddenError("只有管理员可以分配导师关系")
    relation = await _service(request).create(
        **payload.model_dump(),
        assigned_by=int(user.user_id),
        trace_id=request.state.trace_id,
        idempotency_key=idempotency_key,
        actor_role=user.role_code,
    )
    return success(_response(relation), request.state.trace_id, "导师关系已创建")


@router.get("", response_model=Result[list[MentorRelationResponse]])
async def list_relations(
    request: Request,
    user: Annotated[CurrentUser, Depends(current_user)],
) -> Result[list[MentorRelationResponse]]:
    relations = await _service(request).list_for(int(user.user_id), user.role_code)
    return success([_response(item) for item in relations], request.state.trace_id)


@router.patch("/{relation_id}/consent", response_model=Result[MentorRelationResponse])
async def change_consent(
    relation_id: int,
    payload: MentorConsentUpdate,
    request: Request,
    user: Annotated[CurrentUser, Depends(current_user)],
) -> Result[MentorRelationResponse]:
    if user.role_code != "student":
        raise ForbiddenError("只有学生可以修改导师授权")
    relation = await _service(request).change_consent(
        relation_id,
        student_id=int(user.user_id),
        consent_status=payload.consent_status,
        reason=payload.reason,
        trace_id=request.state.trace_id,
    )
    return success(_response(relation), request.state.trace_id, "授权状态已更新")
