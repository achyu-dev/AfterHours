"""Local-only planning. Previews belong to one session and never occupy time."""

import secrets
import sqlite3
from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import Literal
from zoneinfo import ZoneInfo

from backend.approvals import (
    ACTOR,
    AGENDA_ACTION,
    AGENDA_TARGET,
    APPROVAL_SECONDS,
    Conflict,
    Denied,
    Message,
    permitted,
    require_session,
)
from backend.cinema import Match
from backend.intents import Clarify
from backend.planner import Busy, fit
from backend.profile import Preferences
from backend.providers import ProviderFailure
from backend.storage import record_event

type Operation = Literal["schedule", "move", "cancel_plan", "save", "dismiss"]


@dataclass
class LocalCalendar:
    """Injected fixture. None means a connected source could not be read."""

    busy: tuple[Busy, ...] | None = ()

    def read(self) -> tuple[Busy, ...]:
        if self.busy is None:
            raise ProviderFailure("unverified")
        return self.busy


class Plan(Message):
    id: str
    revision: int
    movie: Match
    when: str
    reason: str


class Proposal(Message):
    key: str
    operation: Operation
    movie: Match
    plan_id: str | None
    plan_revision: int
    starts: int
    ends: int
    zone: str
    gap: int
    requested: date
    window: str
    when: str
    reason: str
    expires_at: int


def instant(epoch: int) -> datetime:
    return datetime.fromtimestamp(epoch, UTC)


def label(starts: int, ends: int, zone: str) -> str:
    tz = ZoneInfo(zone)
    a, b = instant(starts).astimezone(tz), instant(ends).astimezone(tz)
    after = f" {b:%a %d %b}" if a.date() != b.date() else ""
    if a.utcoffset() != b.utcoffset():
        return f"{a:%a %d %b %Y · %H:%M %Z}–{b:%H:%M %Z}{after} · {zone}"
    return f"{a:%a %d %b %Y · %H:%M}–{b:%H:%M}{after} · {zone}"


def plans(db: sqlite3.Connection) -> list[Plan]:
    return [
        Plan(
            id=row["id"],
            revision=row["revision"],
            movie=Match.model_validate_json(row["movie"]),
            when=label(row["starts"], row["ends"], row["zone"]),
            reason=row["reason"],
        )
        for row in db.execute(
            """SELECT * FROM plans WHERE owner=? AND status='confirmed'
                                     ORDER BY starts""",
            (ACTOR,),
        )
    ]


def saved(db: sqlite3.Connection) -> list[Match]:
    return [
        Match.model_validate_json(row[0])
        for row in db.execute(
            "SELECT saved_movie FROM movie_choices WHERE owner=? AND status='saved'", (ACTOR,)
        )
    ]


def dismissed(db: sqlite3.Connection) -> set[str]:
    return {
        row[0]
        for row in db.execute(
            "SELECT item_id FROM movie_choices WHERE owner=? AND status='dismissed'", (ACTOR,)
        )
    }


def authorize(db: sqlite3.Connection, session: str, now: int) -> int:
    expires = require_session(db, session, now)
    grant = db.execute(
        "SELECT enabled FROM grants WHERE actor=? AND action=? AND target=?",
        (ACTOR, AGENDA_ACTION, AGENDA_TARGET),
    ).fetchone()
    if not permitted(ACTOR, AGENDA_ACTION, AGENDA_TARGET, granted=bool(grant and grant[0])):
        raise Denied
    return expires


def find_time(
    db: sqlite3.Connection,
    calendar: LocalCalendar,
    settings: Preferences,
    now: int,
    requested: date,
    movie: Match,
    exclude: str | None,
):
    try:
        external = calendar.read()
    except ProviderFailure:
        raise Clarify(
            "Availability unverified. Reconnect the calendar and try again. No hold was created."
        ) from None
    confirmed = []
    for row in db.execute("SELECT * FROM plans WHERE owner=? AND status='confirmed'", (ACTOR,)):
        if row["id"] == exclude:
            # Exclude only an exact app-owned mirror, never unrelated overlapping events.
            external = tuple(
                b
                for b in external
                if not (
                    b.owned_id == exclude
                    and b.start.timestamp() == row["starts"]
                    and b.end.timestamp() == row["ends"]
                )
            )
            continue
        if row["item_id"] == movie.item_id:
            raise Clarify("This film is already on your agenda. Open Agenda to move it.")
        confirmed.append(
            Busy(start=instant(row["starts"]), end=instant(row["ends"]), owned_id=row["id"])
        )
    return fit(settings, instant(now), requested, movie.minutes, external, tuple(confirmed))


def propose(
    db: sqlite3.Connection,
    session: str,
    now: int,
    calendar: LocalCalendar,
    settings: Preferences,
    movie: Match,
    operation: Operation,
    requested: date,
    plan: Plan | None = None,
) -> Proposal:
    expires = authorize(db, session, now)
    starts = ends = 0
    when = plan.when if plan else ""
    reason = {
        "save": "Keep this film in Saved without reserving time.",
        "dismiss": "Hide this film from future suggestions and remove it from Saved.",
        "cancel_plan": "Remove this local hold from the agenda.",
    }.get(operation, "")
    if operation in ("schedule", "move"):
        slot = find_time(db, calendar, settings, now, requested, movie, plan.id if plan else None)
        if not slot:
            raise Clarify(
                f"No {movie.minutes}-minute opening in the next 15 days. "
                "Try a shorter film or change your availability."
            )
        starts, ends = int(slot.start.timestamp()), int(slot.end.timestamp())
        when = label(starts, ends, settings.timezone)
        if plan and plan.when == when:
            raise Clarify("That is already the confirmed time. Choose a different day.")
        actual = slot.start.astimezone(ZoneInfo(settings.timezone)).date()
        alternative = "No fit on the requested day. Next opening · " if actual > requested else ""
        reason = (
            f"{alternative}{movie.minutes} minutes fit within {settings.start}–{settings.end}. "
            f"The {settings.gap_minutes}-minute gap applies between activities only. "
            "Checked the demo calendar and confirmed local plans."
        )
    preview = Proposal(
        key=secrets.token_hex(16),
        operation=operation,
        movie=movie,
        plan_id=plan.id if plan else None,
        plan_revision=plan.revision if plan else 0,
        starts=starts,
        ends=ends,
        zone=settings.timezone,
        gap=settings.gap_minutes,
        requested=requested,
        window=f"{settings.start}–{settings.end}",
        when=when,
        reason=reason,
        expires_at=min(expires, now + APPROVAL_SECONDS),
    )
    db.execute(
        """INSERT INTO approvals(idempotency_key,session_digest,actor,action,target,
                revision,previous,proposed,expires_at,outcome)
                VALUES(?,?,?,?,?,?,?,?,?,'pending')""",
        (
            preview.key,
            session,
            ACTOR,
            AGENDA_ACTION,
            AGENDA_TARGET,
            preview.plan_revision,
            preview.plan_id or "",
            operation,
            preview.expires_at,
        ),
    )
    return preview


def decide(
    db: sqlite3.Connection,
    session: str,
    now: int,
    calendar: LocalCalendar,
    settings: Preferences,
    p: Proposal,
    *,
    confirm: bool,
) -> None:
    if confirm:
        authorize(db, session, now)
    if p.expires_at <= now:
        raise Conflict
    claimed = db.execute(
        """UPDATE approvals SET outcome=?,finished_at=? WHERE idempotency_key=?
         AND session_digest=? AND actor=? AND action=? AND target=? AND revision=? AND previous=?
         AND proposed=? AND expires_at=? AND outcome='pending'""",
        (
            "applied" if confirm else "cancelled",
            now,
            p.key,
            session,
            ACTOR,
            AGENDA_ACTION,
            AGENDA_TARGET,
            p.plan_revision,
            p.plan_id or "",
            p.operation,
            p.expires_at,
        ),
    )
    if not claimed.rowcount:
        raise Conflict
    if not confirm:
        return
    movie = p.movie
    if p.operation in ("save", "dismiss"):
        db.execute(
            """INSERT INTO movie_choices VALUES(?,?,?,?) ON CONFLICT(item_id,owner)
                      DO UPDATE SET status=excluded.status,saved_movie=excluded.saved_movie""",
            (
                movie.item_id,
                ACTOR,
                "saved" if p.operation == "save" else "dismissed",
                movie.model_dump_json() if p.operation == "save" else None,
            ),
        )
        if p.operation == "dismiss":
            record_event(db, "dismissals", "dismissed", now)
        return
    if p.operation == "cancel_plan":
        changed = db.execute(
            """UPDATE plans SET status='cancelled', revision=revision+1
                  WHERE id=? AND owner=? AND revision=? AND status='confirmed'""",
            (p.plan_id, ACTOR, p.plan_revision),
        )
    else:
        if (
            settings.timezone != p.zone
            or settings.gap_minutes != p.gap
            or f"{settings.start}–{settings.end}" != p.window
        ):
            raise Conflict
        slot = find_time(db, calendar, settings, now, p.requested, movie, p.plan_id)
        if not slot or (slot.start.timestamp(), slot.end.timestamp()) != (p.starts, p.ends):
            raise Conflict
        if p.operation == "schedule":
            changed = db.execute(
                """INSERT INTO plans VALUES(?,?,1,?,?,?,?,?,?,?,?,'confirmed','local')""",
                (
                    secrets.token_hex(16),
                    ACTOR,
                    movie.item_id,
                    movie.model_dump_json(),
                    p.reason,
                    p.starts,
                    p.ends,
                    p.zone,
                    p.gap,
                    now,
                ),
            )
        else:
            changed = db.execute(
                """UPDATE plans SET revision=revision+1,starts=?,ends=?,zone=?,
                        gap=?,reason=?,confirmed_at=? WHERE id=? AND owner=? AND revision=?
                        AND item_id=? AND status='confirmed'""",
                (
                    p.starts,
                    p.ends,
                    p.zone,
                    p.gap,
                    p.reason,
                    now,
                    p.plan_id,
                    ACTOR,
                    p.plan_revision,
                    movie.item_id,
                ),
            )
        db.execute(
            "DELETE FROM movie_choices WHERE owner=? AND item_id=? AND status='saved'",
            (ACTOR, movie.item_id),
        )
    if changed.rowcount != 1:
        raise Conflict
