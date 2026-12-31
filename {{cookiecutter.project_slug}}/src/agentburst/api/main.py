"""HTTP application."""

from __future__ import annotations

import asyncio
import re
import sys
import time
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Any

import structlog
from fastapi import APIRouter, Depends, FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse

from agentburst.adapters.telemetry.telemetry import (
    HTTP_REQUESTS,
    HTTP_SECONDS,
    configure_logging,
    serve_metrics,
)
#% if cookiecutter.opentelemetry
from agentburst.adapters.telemetry.telemetry import instrument
#% endif
from agentburst.api import errors
from agentburst.api.deps import request_limit
from agentburst.api.protection import Protection
from agentburst.api.routers import admin, agents, conversations, flows, media
from agentburst.api.routers import live as live_config
#% if cookiecutter.playground
from agentburst import playground
#% endif
#% if cookiecutter.a2a
from agentburst.api.routers import a2a
#% endif
#% if cookiecutter.ag_ui
from agentburst.api.routers import agui
#% endif
#% if cookiecutter.rag
from agentburst.api.routers import knowledge
#% endif
#% if cookiecutter.mcp
from agentburst.api.routers import mcp
#% endif
#% if cookiecutter.mcp_server
from agentburst.api.routers import mcp_server
#% endif
#% if cookiecutter.openai_api
from agentburst.api.routers import openai, responses
#% endif
#% if cookiecutter.schedules
from agentburst.api.routers import schedules
#% endif
from agentburst.bootstrap import build
from agentburst.config import Settings, get_settings
from agentburst.config.settings import Surface
from agentburst.api.gateway import Peer
from agentburst.domain.models import new_id
from agentburst.server import serve, share_metrics
from agentburst.summary import announce, dry_run, dry_run_wanted


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    f = settings.features

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
        async with build(settings) as container:
            app.state.container = container
            await announce(container)
            yield
            await container.runs.shutdown()

    docs = "/docs" if settings.api.docs else None
    app = FastAPI(
        title="__PROJECT_NAME__ API",
        version="1.0.0",
        lifespan=lifespan,
        docs_url=docs,
        redoc_url=None,
        openapi_url="/openapi.json" if docs else None,
    )
    errors.install(app)

    @app.middleware("http")
    async def observe(request: Request, call_next: Any) -> Response:
        given = request.headers.get("x-request-id", "")
        request_id = given if re.fullmatch(r"[\w.-]{1,128}", given) else new_id()
        request.state.request_id = request_id
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(request_id=request_id)
        started, status = time.perf_counter(), 500
        try:
            response = await call_next(request)
            status = response.status_code
        finally:
            route = getattr(request.scope.get("route"), "path", "unmatched")
            HTTP_REQUESTS.labels(request.method, route, status).inc()
            HTTP_SECONDS.labels(request.method, route).observe(time.perf_counter() - started)
        response.headers["X-Request-ID"] = request_id
        return response

    app.add_middleware(
        Protection,
        max_body=settings.api.max_body_kb * 1024 + (int(settings.images.max_mb * 2**20 * 4 / 3) if f.images else 0),
        uploads={
            #% if cookiecutter.rag
            "/v1/files": (settings.storage.max_file_mb + 1) * 2**20,
            #% endif
            "/v1/images": int((settings.images.max_mb + 1) * 2**20),
            "/v1/audio/transcriptions": int((settings.speech.transcription.max_mb + 1) * 2**20),
        },
        headers=settings.api.security_headers,
    )
    if settings.api.cors_origins:
        exposed = ["X-Request-ID", "X-Run-Id", "ETag", "Location"]
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.api.cors_origins,
            allow_methods=settings.api.cors_methods,
            allow_headers=settings.api.cors_headers,
            allow_credentials=settings.api.cors_credentials,
            expose_headers=exposed,
        )

    if settings.api.allowed_hosts:
        app.add_middleware(TrustedHostMiddleware, allowed_hosts=[*settings.api.allowed_hosts, "localhost", "127.0.0.1"])

    if "gateway" in settings.auth.methods:
        app.add_middleware(Peer)  # the last one added is the first to see a request

    # What is not served does not exist: its paths answer 404 and are missing from the docs.
    offered: dict[Surface, tuple[bool, list[APIRouter]]] = {
        "agents": (True, [agents.router]),
        "conversations": (True, [conversations.router]),
        "flows": (f.graph_flows, [flows.router]),
        "admin": (True, [admin.router, *([live_config.router] if f.live_config else [])]),
        "memories": (f.memory, [conversations.memory_router]),
        "images": (f.images, [media.images_router]),
        "audio": (f.speech, [media.audio_router]),
        #% if cookiecutter.rag
        "knowledge": (f.rag, [knowledge.router, knowledge.sources_router, knowledge.files_router]),
        #% endif
        "webhooks": (f.webhooks, [admin.webhooks_router]),
        #% if cookiecutter.openai_api
        "openai": (f.openai_compat, [openai.router, responses.router]),
        #% endif
        #% if cookiecutter.ag_ui
        "agui": (f.agui, [agui.router]),
        #% endif
        #% if cookiecutter.a2a
        "a2a": (f.a2a, [a2a.router]),
        #% endif
        #% if cookiecutter.mcp
        "mcp_servers": (f.mcp, [mcp.router]),
        #% endif
        #% if cookiecutter.mcp_server
        "mcp": (f.mcp_server, [mcp_server.router]),
        #% endif
        #% if cookiecutter.schedules
        "schedules": (f.schedules, [schedules.router]),
        #% endif
    }
    wanted = settings.api.serve
    if off := [name for name in wanted or [] if not offered[name][0]]:
        raise ValueError(f"api.serve names what features switches off: {', '.join(off)}")
    routers = [x for name, (on, group) in offered.items() if on and (wanted is None or name in wanted) for x in group]
    for router in routers:
        app.include_router(router, dependencies=[Depends(request_limit)])

    #% if cookiecutter.playground
    if f.playground:
        app.include_router(playground.router(settings, "__PROJECT_NAME__"))
    #% endif

    @app.get("/health/live", tags=["system"])
    async def live() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/health/ready", tags=["system"])
    async def ready(request: Request) -> JSONResponse:
        checks = request.app.state.container.health

        async def check(run: Any) -> str:
            try:
                async with asyncio.timeout(settings.api.health_timeout):
                    await run()
                return "ok"
            except Exception:
                return "unavailable"

        results = dict(zip(checks, await asyncio.gather(*(check(x) for x in checks.values())), strict=True))
        healthy = all(v == "ok" for v in results.values())
        return JSONResponse(
            {"status": "ok" if healthy else "unavailable", "checks": results}, 200 if healthy else 503
        )

    #% if cookiecutter.opentelemetry
    instrument(app, settings.telemetry.otlp_endpoint)
    #% endif
    return app


def process() -> FastAPI:
    """What every process of the server starts with."""
    settings = get_settings()
    configure_logging(settings.telemetry.log_level, settings.environment == "production")
    if settings.server.processes == 1:
        serve_metrics(settings.telemetry.metrics_port)
    return create_app(settings)


def run() -> None:
    settings = get_settings()
    if dry_run_wanted():
        sys.exit(0 if asyncio.run(dry_run(settings)) else 1)
    configure_logging(settings.telemetry.log_level, settings.environment == "production")
    if settings.server.processes > 1:
        share_metrics(settings)
    serve("agentburst.api.main:process", settings)


if __name__ == "__main__":
    run()
