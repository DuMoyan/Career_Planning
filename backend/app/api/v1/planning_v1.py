from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Header, Request, status
from pydantic import BaseModel, Field

from app.core.dependencies import CurrentUser, current_user
from app.schemas.result import Result, success

router = APIRouter(tags=["职业规划与成长"])


class GoalCreate(BaseModel):
    target_id: int
    target_date: date | None = None
    weekly_hours: float = Field(default=5, ge=1, le=168)
    is_primary: bool = True
    priority_weight: float = Field(default=1, ge=0.01, le=9.99)
    constraints: dict | None = None


class RunCreate(BaseModel):
    goal_id: int


class TaskUpdate(BaseModel):
    status: Literal["TODO", "DOING", "DONE", "DELAYED"]


class CheckinCreate(BaseModel):
    content: str = Field(min_length=1, max_length=2000)
    actual_hours: float = Field(ge=0.1, le=24)
    checkin_type: Literal["NORMAL", "MAKEUP"] = "NORMAL"
    makeup_reason: str | None = None
    proof: dict | None = None


class ReportCreate(BaseModel):
    week_start: date = Field(default_factory=date.today)


def _service(request: Request):
    return request.app.state.planning_v1_service


@router.post("/goals", response_model=Result[dict], status_code=status.HTTP_201_CREATED)
async def create_goal(
    payload: GoalCreate, request: Request, user: Annotated[CurrentUser, Depends(current_user)]
):
    data = await _service(request).create_goal(
        int(user.user_id), payload.model_dump(), user.role_code, request.state.trace_id
    )
    return success(data, request.state.trace_id)


@router.get("/goals", response_model=Result[dict])
async def goals(request: Request, user: Annotated[CurrentUser, Depends(current_user)]):
    items = await _service(request).list_goals(int(user.user_id))
    return success({"items": items, "total": len(items)}, request.state.trace_id)


@router.post("/agent-runs", response_model=Result[dict], status_code=status.HTTP_201_CREATED)
async def create_run(
    payload: RunCreate, request: Request, user: Annotated[CurrentUser, Depends(current_user)]
):
    data = await _service(request).generate(
        int(user.user_id), payload.goal_id, user.role_code, request.state.trace_id
    )
    return success(data, request.state.trace_id)


@router.get("/agent-runs/{run_uuid}", response_model=Result[dict])
async def run_detail(
    run_uuid: str, request: Request, user: Annotated[CurrentUser, Depends(current_user)]
):
    return success(
        await _service(request).get_run(int(user.user_id), run_uuid), request.state.trace_id
    )


@router.get("/plans", response_model=Result[dict])
async def plans(request: Request, user: Annotated[CurrentUser, Depends(current_user)]):
    items = await _service(request).list_plans(int(user.user_id))
    return success({"items": items, "total": len(items)}, request.state.trace_id)


@router.get("/plans/{plan_id}", response_model=Result[dict])
async def plan_detail(
    plan_id: int, request: Request, user: Annotated[CurrentUser, Depends(current_user)]
):
    return success(
        await _service(request).get_plan(int(user.user_id), plan_id), request.state.trace_id
    )


@router.post("/plans/{plan_id}/activate", response_model=Result[dict])
async def activate_plan(
    plan_id: int,
    request: Request,
    user: Annotated[CurrentUser, Depends(current_user)],
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
):
    data = await _service(request).activate(
        int(user.user_id), plan_id, user.role_code, request.state.trace_id
    )
    return success(data, request.state.trace_id)


@router.get("/tasks", response_model=Result[dict])
async def tasks(
    request: Request,
    user: Annotated[CurrentUser, Depends(current_user)],
    task_status: str | None = None,
):
    items = await _service(request).list_tasks(int(user.user_id), task_status)
    return success({"items": items, "total": len(items)}, request.state.trace_id)


@router.patch("/tasks/{task_id}", response_model=Result[dict])
async def update_task(
    task_id: int,
    payload: TaskUpdate,
    request: Request,
    user: Annotated[CurrentUser, Depends(current_user)],
):
    data = await _service(request).update_task(
        int(user.user_id), task_id, payload.status, user.role_code, request.state.trace_id
    )
    return success(data, request.state.trace_id)


@router.post(
    "/tasks/{task_id}/checkins", response_model=Result[dict], status_code=status.HTTP_201_CREATED
)
async def checkin(
    task_id: int,
    payload: CheckinCreate,
    request: Request,
    user: Annotated[CurrentUser, Depends(current_user)],
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
):
    data = await _service(request).checkin(
        int(user.user_id),
        task_id,
        payload.model_dump(),
        idempotency_key,
        user.role_code,
        request.state.trace_id,
    )
    return success(data, request.state.trace_id)


@router.get("/tasks/{task_id}/checkins", response_model=Result[dict])
async def checkins(
    task_id: int, request: Request, user: Annotated[CurrentUser, Depends(current_user)]
):
    items = await _service(request).list_checkins(int(user.user_id), task_id)
    return success({"items": items, "total": len(items)}, request.state.trace_id)


@router.post("/weekly-reports", response_model=Result[dict], status_code=status.HTTP_201_CREATED)
async def generate_report(
    payload: ReportCreate, request: Request, user: Annotated[CurrentUser, Depends(current_user)]
):
    data = await _service(request).generate_report(
        int(user.user_id), payload.week_start, user.role_code, request.state.trace_id
    )
    return success(data, request.state.trace_id)


@router.get("/weekly-reports", response_model=Result[dict])
async def reports(request: Request, user: Annotated[CurrentUser, Depends(current_user)]):
    items = await _service(request).list_reports(int(user.user_id))
    return success({"items": items, "total": len(items)}, request.state.trace_id)


@router.get("/events/alerts", response_model=Result[dict])
async def alerts(request: Request, user: Annotated[CurrentUser, Depends(current_user)]):
    items = await _service(request).list_alerts(int(user.user_id))
    return success({"items": items, "total": len(items)}, request.state.trace_id)
