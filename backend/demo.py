"""Opt-in local approval surface backed exclusively by fictional fixtures."""

import sqlite3
from collections.abc import AsyncGenerator, Awaitable, Callable
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from backend.approvals import (
    SESSION_SECONDS,
    Approvals,
    Change,
    Conflict,
    Decision,
    Denied,
    Message,
    Preview,
    Setting,
)
from backend.clock import Clock, SystemClock
from backend.fixtures import fixtures
from backend.main import health
from backend.providers import Lookup, Movie, Observation, ProviderFailure
from backend.storage import Database

COOKIE = "afterhours_demo"
WEB_ORIGIN = "http://127.0.0.1:3000"


class Snapshot(Message):
    setting: Setting
    movie: Observation[Movie]


def error(status: int, detail: str) -> JSONResponse:
    return JSONResponse({"detail": detail}, status_code=status)


def create_demo(store: Database, clock: Clock, *, origin: str = WEB_ORIGIN) -> FastAPI:
    service = Approvals(store, clock)
    providers = fixtures(clock)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncGenerator[None]:
        service.initialize_demo()
        yield

    app = FastAPI(openapi_url=None, lifespan=lifespan)
    app.add_api_route("/health", health, methods=["GET"])

    @app.middleware("http")
    async def guard(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        if request.url.path == "/health" and request.method == "GET":
            return await call_next(request)
        headers = request.headers
        if (
            request.client is None
            or request.client.host != "127.0.0.1"
            or headers.getlist("host") != ["127.0.0.1:8000"]
            or headers.getlist("origin") != [origin]
            or request.method != "POST"
            or headers.getlist("x-afterhours") != ["demo"]
            or headers.get("content-type", "").split(";")[0] != "application/json"
        ):
            return error(403, "Open the local demo to continue.")
        try:
            response = await call_next(request)
        except Denied:
            return error(403, "Permission denied or session expired.")
        except Conflict:
            return error(409, "This change is no longer available. Refresh the preview.")
        except sqlite3.Error, ProviderFailure:
            return error(503, "Local demo unavailable. Reload before trying again.")
        response.headers["Cache-Control"] = "no-store"
        return response

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[origin],
        allow_methods=["POST"],
        allow_headers=["Content-Type", "X-AfterHours"],
        allow_credentials=True,
    )

    @app.exception_handler(RequestValidationError)
    async def invalid_request(_: Request, __: RequestValidationError) -> JSONResponse:
        return error(400, "I can't make that change.")

    @app.post("/local/session")
    async def session(request: Request, response: Response) -> Snapshot:
        movie = await providers.movie.fetch(Lookup(item_id="film-1"))
        token, setting = await run_in_threadpool(
            service.open_session, request.cookies.get(COOKIE, "")
        )
        response.set_cookie(
            COOKIE,
            token,
            httponly=True,
            samesite="strict",
            path="/local",
            max_age=SESSION_SECONDS,
        )
        return Snapshot(setting=setting, movie=movie)

    @app.post("/local/preview")
    def preview(request: Request, change: Change) -> Preview:
        return service.propose(request.cookies.get(COOKIE, ""), change)

    @app.post("/local/decision")
    def decision(request: Request, decision: Decision) -> Setting:
        return service.decide(request.cookies.get(COOKIE, ""), decision)

    return app


app = create_demo(Database(Path(__file__).resolve().parents[1] / "runtime", "demo"), SystemClock())
