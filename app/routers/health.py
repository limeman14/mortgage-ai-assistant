from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from app.services.health import check_ready

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/live")
def live() -> dict[str, str]:
    return {"status": "live"}


@router.get("/ready", response_model=None)
def ready(request: Request):
    if check_ready(request.app.state.pool):
        return {"status": "ready"}
    return JSONResponse(status_code=503, content={"status": "not_ready"})
