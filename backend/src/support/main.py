import os
from collections.abc import Awaitable, Callable
from pathlib import Path

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from starlette.middleware.trustedhost import TrustedHostMiddleware

from support.analysis import router as analysis
from support.auth import router
from support.db import engine
from support.knowledge import router as knowledge
from support.privacy import router as privacy
from support.review import router as review
from support.tickets import router as tickets
from support.workspace import router as workspace

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])
app.include_router(router, prefix="/api/v1")
app.include_router(tickets, prefix="/api/v1")
app.include_router(knowledge, prefix="/api/v1")
app.include_router(analysis, prefix="/api/v1")
app.include_router(review, prefix="/api/v1")
app.include_router(workspace, prefix="/api/v1")
app.include_router(privacy, prefix="/api/v1")


@app.middleware("http")
async def local_only(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    if request.method not in {"GET", "HEAD"}:
        size = request.headers.get("content-length", "")
        if (
            "transfer-encoding" in request.headers
            or len(request.headers.getlist("content-length")) != 1
        ):
            return Response(status_code=413)
        if not size.isdecimal() or len(size) > 8 or int(size) > 131072:
            return Response(status_code=413)
        origin = request.headers.get("origin")
        if request.headers.get("x-support-request") != "1" or (
            origin and origin not in {"http://localhost:8080", "https://localhost:8080"}
        ):
            return Response(status_code=403)
    result = await call_next(request)
    result.headers["Cache-Control"] = "no-store"
    result.headers["X-Content-Type-Options"] = "nosniff"
    result.headers["Content-Security-Policy"] = (
        "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'; "
        "script-src 'self'; style-src 'self'; font-src 'self'; img-src 'self' data:; connect-src 'self'"
    )
    result.headers["Referrer-Policy"] = "no-referrer"
    return result


@app.exception_handler(SQLAlchemyError)
async def unavailable(request: Request, exc: SQLAlchemyError) -> JSONResponse:
    return JSONResponse({"detail": "Database operation unavailable"}, status_code=503)


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse({"detail": "Invalid input"}, status_code=422)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "mode": os.getenv("SUPPORT_TRIAL", "demo")}


@app.get("/ready")
def ready() -> Response:
    try:
        with engine.connect() as conn:
            conn.execute(
                text(
                    "SELECT u.id,t.id,t.triage_state,r.id,o.id,m.digest FROM users u,tickets t,ai_runs r,outbox o,retired_messages m LIMIT 0"
                )
            )
    except SQLAlchemyError:
        return Response(status_code=503)
    return Response(status_code=204)


if Path("/app/web/index.html").is_file():
    app.mount("/", StaticFiles(directory="/app/web", html=True), name="workspace")
