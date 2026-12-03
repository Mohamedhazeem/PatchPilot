"""Health endpoints."""

from __future__ import annotations

from fastapi import FastAPI


def register(app: FastAPI) -> None:
    @app.get("/health/ready")
    async def ready() -> dict:
        # DB ping
        try:
            from services.api.deps import _engine
            from sqlalchemy import text

            with _engine().connect() as conn:
                conn.execute(text("SELECT 1"))
            db = "ok"
        except Exception:
            db = "down"
        status = 200 if db == "ok" else 503
        from fastapi.responses import JSONResponse

        body = {"status": "ready" if db == "ok" else "not_ready", "db": db}
        return JSONResponse(status_code=status, content=body)
