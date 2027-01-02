"""Loopback assistant with fictional providers and explicit profile selection."""

import sqlite3
from collections.abc import AsyncGenerator, Awaitable, Callable
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from backend.agenda import LocalCalendar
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
from backend.assistant import Assistant, Conversation, offline_items
from backend.cinema import fixture_catalog
from backend.clock import Clock, ManualClock, SystemClock
from backend.fixtures import fixtures
from backend.history import Decision as HistoryDecision
from backend.history import History, Listing, Outcome, Query
from backend.intents import Turn
from backend.llama import LocalModel
from backend.main import health
from backend.profile import Profiles, Settings
from backend.providers import Lookup, Movie, Observation, ProviderFailure
from backend.storage import Database
from backend.tmdb import MovieSources

COOKIE = "afterhours_demo"
WEB_ORIGIN = "http://127.0.0.1:3000"
ROOT = Path(__file__).resolve().parents[1]


class Snapshot(Message):
    setting: Setting
    movie: Observation[Movie]


class Workspace(Message):
    settings: Settings
    conversation: Conversation
    demo: bool
    model_enabled: bool
    replay: bool


def error(status: int, detail: str) -> JSONResponse:
    return JSONResponse({"detail": detail}, status_code=status)


def create_demo(
    store: Database,
    clock: Clock,
    *,
    origin: str = WEB_ORIGIN,
    profile_path: Path | None = None,
    model: LocalModel | None = None,
    calendar: LocalCalendar | None = None,
    sources: MovieSources | None = None,
) -> FastAPI:
    if store.mode != "demo":
        raise Denied
    return _create_local(
        store, clock, origin, profile_path or ROOT / "USER.example.md", model, calendar, sources
    )


def _create_local(
    store: Database,
    clock: Clock,
    origin: str,
    profile_path: Path,
    model: LocalModel | None = None,
    calendar: LocalCalendar | None = None,
    sources: MovieSources | None = None,
) -> FastAPI:
    service = Approvals(store, clock)
    history = History(service, temporary=store.root != ROOT / "runtime")
    providers = fixtures(clock)
    profiles = Profiles(profile_path)
    demo = store.mode == "demo"
    assistant: Assistant

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncGenerator[None]:
        nonlocal assistant
        if demo:
            service.initialize_demo()
        else:
            store.initialize()
        assistant = Assistant(
            service,
            profiles,
            await offline_items(providers),
            model,
            fixture_catalog(clock),
            calendar or LocalCalendar(),
            sources,
        )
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
            return error(403, "Open the local app to continue.")
        try:
            response = await call_next(request)
        except Denied:
            return error(403, "Permission denied or session expired.")
        except Conflict:
            return error(409, "This change is no longer available. Refresh the preview.")
        except sqlite3.Error, ProviderFailure:
            return error(503, "Local service unavailable. Reload before trying again.")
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

    def set_session(response: Response, token: str) -> None:
        response.set_cookie(
            COOKIE, token, httponly=True, samesite="strict", path="/local", max_age=SESSION_SECONDS
        )

    @app.post("/local/workspace")
    def workspace(request: Request, response: Response) -> Workspace:
        token = service.session_token(request.cookies.get(COOKIE, ""))
        set_session(response, token)
        return Workspace(
            settings=profiles.get(),
            conversation=assistant.run(token),
            demo=demo,
            model_enabled=model is not None,
            replay=isinstance(clock, ManualClock),
        )

    @app.post("/local/reload")
    def reload_profile(request: Request) -> Settings:
        assistant.run(request.cookies.get(COOKIE, ""))
        return profiles.get(reload=True)

    @app.post("/local/turn")
    def turn(request: Request, turn: Turn) -> Conversation:
        return assistant.run(request.cookies.get(COOKIE, ""), turn)

    @app.post("/local/history")
    def inspect_history(request: Request, query: Query) -> Listing:
        return history.inspect(request.cookies.get(COOKIE, ""), query)

    @app.post("/local/history/preview")
    def preview_clear(request: Request, query: Query) -> Listing:
        return history.inspect(request.cookies.get(COOKIE, ""), query, preview=True)

    @app.post("/local/history/decision")
    def clear_history(request: Request, decision: HistoryDecision) -> Outcome:
        return history.decide(request.cookies.get(COOKIE, ""), decision)

    if not demo:
        return app

    @app.post("/local/session")
    async def session(request: Request, response: Response) -> Snapshot:
        movie = await providers.movie.fetch(Lookup(item_id="film-1"))
        token, setting = await run_in_threadpool(
            service.open_session, request.cookies.get(COOKIE, "")
        )
        set_session(response, token)
        return Snapshot(setting=setting, movie=movie)

    @app.post("/local/preview")
    def preview(request: Request, change: Change) -> Preview:
        return service.propose(request.cookies.get(COOKIE, ""), change)

    @app.post("/local/decision")
    def decision(request: Request, decision: Decision) -> Setting:
        return service.decide(request.cookies.get(COOKIE, ""), decision)

    return app


app = create_demo(Database(ROOT / "runtime", "demo"), SystemClock())


def model_demo() -> FastAPI:
    return create_demo(Database(ROOT / "runtime", "demo"), SystemClock(), model=LocalModel())


def model_personal() -> FastAPI:
    return _create_local(
        Database(ROOT / "runtime", "live"),
        SystemClock(),
        WEB_ORIGIN,
        ROOT / "USER.md",
        LocalModel(),
    )


def personal() -> FastAPI:
    """Explicit opt-in to the owner's private profile without inference."""
    return _create_local(
        Database(ROOT / "runtime", "live"), SystemClock(), WEB_ORIGIN, ROOT / "USER.md"
    )
