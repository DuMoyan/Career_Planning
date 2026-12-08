from datetime import date, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Request, status
from pydantic import BaseModel, Field

from app.core.dependencies import CurrentUser, current_user
from app.schemas.result import Result, success

router = APIRouter(tags=["去向、导师与管理中心"])


class OutcomeCreate(BaseModel):
    track_type: Literal["JOB", "PROGRAM"]
    org_name: str = Field(min_length=1, max_length=128)
    role_name: str = Field(min_length=1, max_length=128)
    target_id: int | None = None
    channel: str | None = None
    started_at: date | None = None
    deadline: date | None = None
    current_stage: str = Field(min_length=1, max_length=32)
    materials: list[dict] = Field(default_factory=list)
    notes: str | None = None
    visibility: Literal["PRIVATE", "MENTOR", "SCHOOL"] = "PRIVATE"


class StageUpdate(BaseModel):
    current_stage: str = Field(min_length=1, max_length=32)
    note: str | None = None
    review: dict | None = None


class CommentCreate(BaseModel):
    student_id: int
    content: str = Field(min_length=1, max_length=1000)


class AppointmentCreate(BaseModel):
    scheduled_at: datetime
    topic: str = Field(min_length=1, max_length=255)
    note: str | None = None


def _service(request: Request):
    return request.app.state.operations_v1_service


@router.post("/outcomes", response_model=Result[dict], status_code=status.HTTP_201_CREATED)
async def create_outcome(
    payload: OutcomeCreate, request: Request, user: Annotated[CurrentUser, Depends(current_user)]
):
    data = await _service(request).create_outcome(
        int(user.user_id), payload.model_dump(), user.role_code, request.state.trace_id
    )
    return success(data, request.state.trace_id)


@router.get("/outcomes", response_model=Result[dict])
async def outcomes(request: Request, user: Annotated[CurrentUser, Depends(current_user)]):
    items = await _service(request).list_outcomes(int(user.user_id), user.role_code)
    return success({"items": items, "total": len(items)}, request.state.trace_id)


@router.patch("/outcomes/{track_id}/stage", response_model=Result[dict])
async def advance_outcome(
    track_id: int,
    payload: StageUpdate,
    request: Request,
    user: Annotated[CurrentUser, Depends(current_user)],
):
    data = await _service(request).advance_outcome(
        int(user.user_id), track_id, payload.model_dump(), user.role_code, request.state.trace_id
    )
    return success(data, request.state.trace_id)


@router.get("/mentor/students", response_model=Result[dict])
async def mentor_students(request: Request, user: Annotated[CurrentUser, Depends(current_user)]):
    items = await _service(request).mentor_students(int(user.user_id), user.role_code)
    return success({"items": items, "total": len(items)}, request.state.trace_id)


@router.get("/mentor/students/{student_id}", response_model=Result[dict])
async def mentor_detail(
    student_id: int, request: Request, user: Annotated[CurrentUser, Depends(current_user)]
):
    return success(
        await _service(request).mentor_detail(int(user.user_id), student_id, user.role_code),
        request.state.trace_id,
    )


@router.post("/mentor/plans/{plan_id}/comments", response_model=Result[dict])
async def mentor_comment(
    plan_id: int,
    payload: CommentCreate,
    request: Request,
    user: Annotated[CurrentUser, Depends(current_user)],
):
    data = await _service(request).add_comment(
        int(user.user_id),
        payload.student_id,
        plan_id,
        payload.content,
        user.role_code,
        request.state.trace_id,
    )
    return success(data, request.state.trace_id)


@router.post("/mentor/students/{student_id}/appointments", response_model=Result[dict])
async def appointment(
    student_id: int,
    payload: AppointmentCreate,
    request: Request,
    user: Annotated[CurrentUser, Depends(current_user)],
):
    data = await _service(request).appointment(
        int(user.user_id),
        student_id,
        payload.model_dump(mode="json"),
        user.role_code,
        request.state.trace_id,
    )
    return success(data, request.state.trace_id)


@router.get("/collaboration", response_model=Result[dict])
async def collaboration(request: Request, user: Annotated[CurrentUser, Depends(current_user)]):
    items = await _service(request).collaboration(int(user.user_id))
    return success({"items": items, "total": len(items)}, request.state.trace_id)


@router.get("/admin/dashboard", response_model=Result[dict])
async def admin_dashboard(request: Request, user: Annotated[CurrentUser, Depends(current_user)]):
    return success(await _service(request).dashboard(user.role_code), request.state.trace_id)


@router.get("/admin/export/students", response_model=Result[dict])
async def export_students(request: Request, user: Annotated[CurrentUser, Depends(current_user)]):
    items = await _service(request).export_students(user.role_code)
    return success({"items": items, "total": len(items), "masked": True}, request.state.trace_id)
