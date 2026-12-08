from fastapi import APIRouter, Request

from app.schemas.result import Result, success

api_router = APIRouter()


@api_router.get("/health", response_model=Result[dict[str, str]])
async def health(request: Request) -> Result[dict[str, str]]:
    return success({"status": "ok"}, request.state.trace_id)
