"""FastAPI application: error envelope + request-context middleware."""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from patchpilot.infrastructure.errors import INTERNAL, envelope
from patchpilot.infrastructure.logging import configure

configure()
app = FastAPI(title="PatchPilot API", version="0.1.0")


@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    request_id = request.headers.get("x-request-id", "generated")
    request.state.request_id = request_id
    try:
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Request-ID"] = request_id
        return response
    except Exception:
        return JSONResponse(
            status_code=500,
            content=envelope(INTERNAL, "internal error", request_id),
        )


@app.get("/health/live")
async def live() -> dict:
    return {"status": "ok"}


from services.api.routers import approvals, health, issues, me, repositories, runs, usage  # noqa: E402

app.include_router(repositories.router)
app.include_router(issues.router)
app.include_router(me.router)
app.include_router(runs.router)
app.include_router(approvals.router)
app.include_router(usage.router)
health.register(app)
