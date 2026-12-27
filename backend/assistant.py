"""One ordered conversation per session. Store bounded context without transcripts."""

import sqlite3
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from backend.approvals import (
    Approvals,
    Conflict,
    TimerPreview,
    decide_timer,
    digest,
    preview_timer,
    require_session,
)
from backend.clock import local_time
from backend.intents import (
    Clarify,
    Command,
    Confirm,
    Day,
    Intent,
    Select,
    Text,
    Timer,
    Turn,
    Unrecognized,
    When,
    parse,
)
from backend.llama import Interpretation, LocalModel, ModelError, eligible
from backend.profile import Profiles
from backend.providers import Lookup, Providers

REFERENCE_SECONDS = 1800
WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")


def resolve_day(day: Day, today: date) -> date:
    if day == "today":
        return today
    if day == "tomorrow":
        return today + timedelta(days=1)
    return today + timedelta(days=(WEEKDAYS.index(day) - today.weekday()) % 7 or 7)


class Item(BaseModel):
    item_id: str
    label: str
    category: str


async def offline_items(providers: Providers) -> dict[str, Item]:
    film = (await providers.movie.fetch(Lookup(item_id="film-1"))).result
    book = (await providers.book.fetch(Lookup(item_id="book-1"))).result
    album = (await providers.album.fetch(Lookup(item_id="album-1"))).result
    items = [
        Item(item_id=film.source.item_id, label=film.title, category="Movies"),
        Item(item_id=book.source.item_id, label=book.title, category="Books"),
        Item(item_id=album.source.item_id, label=album.title, category="Albums"),
        Item(item_id="plan-screening", label=f"Screening of {film.title}", category="Sample plan"),
    ]
    return {item.item_id: item for item in items}


class Context(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    ids: tuple[str, ...] = Field(default=(), max_length=3)
    selected: str | None = None
    day: date | None = None
    references_until: int = 0
    referenced_at: int | None = None
    pending_revision: int | None = None
    pending: TimerPreview | None = None
    timer_until: int | None = None

    def forget(self) -> None:
        self.ids, self.selected, self.day = (), None, None
        self.referenced_at, self.references_until = None, 0


class Reply(BaseModel):
    status: Literal["suggestion", "clarification", "pending", "completed", "failure"]
    intent: str
    source: str
    message: str
    change: str = "Nothing changed."
    items: list[Item] = Field(default_factory=list)


class Conversation(BaseModel):
    revision: int
    selected: Item | None
    day: date | None
    pending: TimerPreview | None
    timer_until: int | None
    reply: Reply | None


@dataclass(frozen=True)
class Assistant:
    policy: Approvals
    profiles: Profiles
    items: dict[str, Item]
    model: LocalModel | None = None

    def run(self, token: str, turn: Turn | None = None) -> Conversation:
        try:
            return self._run(token, turn)
        except Unrecognized:
            # The first transaction checked session, revision and pending work.
            # Release it during inference, then recheck against current state.
            if not self.model or not turn or not isinstance(turn.intent, Text):
                raise
            result: Interpretation | ModelError
            try:
                result = self.model.interpret(turn.intent.text)
            except ModelError as error:
                result = error
            return self._run(token, turn, result)

    def _run(
        self, token: str, turn: Turn | None, result: Interpretation | ModelError | None = None
    ) -> Conversation:
        session = digest(token)
        with self.policy.store.transaction(write=turn is not None) as db:
            now = int(self.policy.clock.now().timestamp())
            require_session(db, session, now)
            row = db.execute(
                "SELECT revision,state FROM conversations WHERE session_digest=?", (session,)
            ).fetchone()
            revision = row["revision"] if row else 0
            state = Context.model_validate_json(row["state"]) if row else Context()
            if state.references_until <= now:
                state.forget()
            if state.pending and state.pending.expires_at <= now:
                state.pending = state.pending_revision = None
            if state.timer_until and state.timer_until <= now and not state.pending:
                state.timer_until = None
            reply = None
            if turn:
                if revision != turn.revision:
                    raise Conflict
                try:
                    if isinstance(result, ModelError):
                        raise Clarify(
                            f"Local model error ({result.reason}). Try Show ideas or Sample plan."
                        )
                    if result and result.request == "unknown":
                        raise Clarify("Which idea, plan or date did you mean?")
                    intent = (
                        parse(result.request, state.ids)
                        if result
                        else parse(turn.intent.text, state.ids)
                        if isinstance(turn.intent, Text)
                        else turn.intent
                    )
                    reply = self._apply(db, session, now, revision, state, intent)
                    if result:
                        reply.message = f"{result.phrase} {reply.message}"
                        reply.source = f"Local model · {reply.source}"
                    if isinstance(intent, (Select, When)) or (
                        isinstance(intent, Command) and intent.kind in {"suggest", "plans"}
                    ):
                        state.referenced_at = now
                except Clarify as error:
                    if (
                        isinstance(error, Unrecognized)
                        and not result
                        and self.model
                        and not state.pending
                        and isinstance(turn.intent, Text)
                        and eligible(turn.intent.text)
                    ):
                        raise
                    reply = Reply(
                        status="failure" if isinstance(result, ModelError) else "clarification",
                        intent="Clarify request",
                        source="Local model" if result else "Limited offline parser",
                        message=str(error),
                        items=[self.items[key] for key in state.ids if key in self.items]
                        if not state.selected and not state.pending
                        else [],
                    )
                else:
                    revision += 1
                    db.execute(
                        """INSERT INTO conversations VALUES (?,?,?)
                        ON CONFLICT(session_digest) DO UPDATE SET
                            revision=excluded.revision, state=excluded.state""",
                        (session, revision, state.model_dump_json()),
                    )
            return Conversation(
                revision=revision,
                selected=self.items.get(state.selected or ""),
                day=state.day,
                pending=state.pending,
                timer_until=state.timer_until,
                reply=reply,
            )

    def _apply(
        self,
        db: sqlite3.Connection,
        session: str,
        now: int,
        revision: int,
        state: Context,
        intent: Intent,
    ) -> Reply:
        pending = state.pending
        approval_revision = state.pending_revision or revision
        if isinstance(intent, Confirm):
            if not pending or intent.preview != pending:
                raise Conflict
            state.timer_until = decide_timer(
                db, session, now, approval_revision, pending, state.timer_until, confirm=True
            )
            state.pending = state.pending_revision = None
            return Reply(
                status="completed",
                intent="Timer",
                source="Local session",
                message="The session clock is updated.",
                change=f"Started a {pending.minutes}-minute timer."
                if pending.minutes
                else "Stopped the timer.",
            )
        if isinstance(intent, Command) and intent.kind == "cancel":
            if pending:
                decide_timer(
                    db, session, now, approval_revision, pending, state.timer_until, confirm=False
                )
                state.pending = state.pending_revision = None
                change = "Cancelled the preview. The timer is unchanged."
            else:
                state.forget()
                change = "Cleared the selection and draft. No plan changed."
            return Reply(
                status="completed",
                intent="Cancel",
                source="Local session",
                message="Cancelled.",
                change=change,
            )
        if isinstance(intent, Timer) or (
            isinstance(intent, Command) and intent.kind == "stop_timer"
        ):
            if self.policy.store.mode != "demo":
                raise Clarify("Session timers are only available in the fictional demo.")
            minutes = intent.minutes if isinstance(intent, Timer) else 0
            if minutes == 0 and (state.timer_until or 0) <= now:
                raise Clarify("There is no running timer. Use “cancel” to discard a preview.")
            if pending:
                decide_timer(
                    db, session, now, approval_revision, pending, state.timer_until, confirm=False
                )
            state.pending_revision = revision + 1
            state.pending = preview_timer(
                db, session, now, revision + 1, minutes, state.timer_until
            )
            verb = "Replace the current timer with" if (state.timer_until or 0) > now else "Start"
            return Reply(
                status="pending",
                intent="Timer preview",
                source="Local session",
                message=f"{verb} a {minutes}-minute countdown?"
                if minutes
                else "Stop the current countdown?",
            )
        if pending:
            raise Clarify("Confirm or cancel the timer preview first.")
        settings = self.profiles.get().values
        if isinstance(intent, Command):
            plans = intent.kind == "plans"
            if plans:
                items = [self.items["plan-screening"]]
            else:
                order = [mode.casefold() for mode in settings.modes]
                items = [item for item in self.items.values() if item.category != "Sample plan"]
                items.sort(
                    key=lambda item: (
                        order.index(item.category.casefold())
                        if item.category.casefold() in order
                        else len(order)
                    )
                )
            state.ids = tuple(item.item_id for item in items)
            state.selected = items[0].item_id if len(items) == 1 else None
            state.day = None
            state.references_until = now + REFERENCE_SECONDS
            return Reply(
                status="suggestion",
                intent="Show plans" if plans else "Suggest ideas",
                source="Fictional plan" if plans else "Fictional catalog and preferences",
                message="Try “move that to Friday” to draft a date."
                if plans
                else "Pick one to explore a date.",
                items=items,
            )
        if isinstance(intent, Select):
            if intent.item_id not in state.ids or intent.item_id not in self.items:
                raise Clarify("That result is no longer available. Ask for ideas or plans again.")
            state.selected, state.day = intent.item_id, None
            item = self.items[intent.item_id]
            return Reply(
                status="suggestion",
                intent="Select result",
                source="Fictional catalog and plans",
                message=f"{item.label} selected. Which day?",
                change="Selection only.",
            )
        if isinstance(intent, When):
            if state.selected is None or state.selected not in state.ids:
                raise Clarify("Which item do you mean? Select one result or show plans first.")
            item = self.items.get(state.selected)
            if item is None:
                raise Clarify("That selection has expired. Ask for ideas or plans again.")
            today = local_time(self.policy.clock.now(), settings.timezone).date()
            state.day = resolve_day(intent.day, today)
            return Reply(
                status="suggestion",
                intent="Draft a date",
                source=settings.timezone,
                message=f"{item.label} · {state.day:%A, %d %B %Y}",
                change="Draft only. No plan was scheduled or moved.",
            )
        raise Conflict
