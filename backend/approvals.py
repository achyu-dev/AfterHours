"""Single policy boundary for a narrow, local and reversible operation."""

import hashlib
import secrets
import sqlite3
from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from backend.clock import Clock
from backend.storage import Database

ACTOR = "local"
ACTION = "set_clock_format"
TARGET = "demo.clock"
SESSION_SECONDS = 3600
APPROVAL_SECONDS = 300
type Format = Literal["12h", "24h"]


class Denied(Exception):
    """No current authority for this request."""


class Conflict(Exception):
    """The supplied change cannot be applied to the current state."""


class Message(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid", hide_input_in_errors=True)


class Setting(Message):
    format: Format
    revision: int = Field(ge=0)


class Change(Message):
    action: Literal["set_clock_format"]
    target: Literal["demo.clock"]
    revision: int = Field(ge=0)
    proposed: Format


class Preview(Change):
    previous: Format
    expires_at: int
    idempotency_key: str = Field(pattern=r"^[a-f0-9]{32}$")


class Decision(Message):
    preview: Preview
    choice: Literal["confirm", "cancel"]


def permitted(actor: str, action: str, target: str, *, granted: bool = False) -> bool:
    # A grant cannot create an action or confer ownership of another resource.
    return granted and (actor, action, target) == (ACTOR, ACTION, TARGET)


def digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _current(db: sqlite3.Connection, actor: str) -> Setting:
    row = db.execute(
        "SELECT format, revision FROM clock_settings WHERE target=? AND owner=?",
        (TARGET, actor),
    ).fetchone()
    if row is None:
        raise Denied
    return Setting(**dict(row))


def _authorize(db: sqlite3.Connection, session: str, change: Change, now: int) -> str:
    row = db.execute(
        """SELECT s.actor, g.enabled FROM sessions s
           JOIN grants g ON g.actor=s.actor
           WHERE s.digest=? AND s.expires_at>? AND g.action=? AND g.target=?""",
        (session, now, change.action, change.target),
    ).fetchone()
    if row is None or not permitted(
        row["actor"], change.action, change.target, granted=row["enabled"] == 1
    ):
        raise Denied
    return row["actor"]


@dataclass(frozen=True)
class Approvals:
    store: Database
    clock: Clock

    def initialize_demo(self) -> None:
        """Only the explicitly started demo grants local clock edits on first use."""
        if self.store.mode != "demo":
            raise Denied
        self.store.initialize()
        with self.store.transaction() as db:
            created = db.execute(
                "INSERT OR IGNORE INTO clock_settings VALUES (?, ?, '12h', 0)", (TARGET, ACTOR)
            )
            if created.rowcount:
                db.execute("INSERT INTO grants VALUES (?, ?, ?, 1)", (ACTOR, ACTION, TARGET))

    def set_clock_grant(self, *, enabled: bool) -> None:
        """Trusted application configuration only. Never exposed to a request handler."""
        with self.store.transaction() as db:
            scope = (ACTOR, ACTION, TARGET)
            db.execute(
                "UPDATE grants SET enabled=? WHERE actor=? AND action=? AND target=?",
                (int(enabled), *scope),
            )
            if not enabled:
                db.execute(
                    """UPDATE approvals SET outcome='revoked'
                       WHERE actor=? AND action=? AND target=? AND outcome='pending'""",
                    scope,
                )

    def open_session(self, existing: str) -> tuple[str, Setting]:
        with self.store.transaction() as db:
            now = int(self.clock.now().timestamp())
            db.execute("DELETE FROM sessions WHERE expires_at<=?", (now,))
            db.execute(
                "UPDATE approvals SET outcome='expired' WHERE outcome='pending' AND expires_at<=?",
                (now,),
            )
            known = db.execute(
                "SELECT 1 FROM sessions WHERE digest=? AND actor=?", (digest(existing), ACTOR)
            ).fetchone()
            if not known:
                existing = secrets.token_urlsafe(32)
                db.execute(
                    "INSERT INTO sessions VALUES (?, ?, ?)",
                    (digest(existing), ACTOR, now + SESSION_SECONDS),
                )
            return existing, _current(db, ACTOR)

    def propose(self, token: str, change: Change) -> Preview:
        session = digest(token)
        with self.store.transaction() as db:
            now = int(self.clock.now().timestamp())
            actor = _authorize(db, session, change, now)
            current = _current(db, actor)
            if change.revision != current.revision or change.proposed == current.format:
                raise Conflict
            expiry = db.execute(
                "SELECT expires_at FROM sessions WHERE digest=?", (session,)
            ).fetchone()[0]
            preview = Preview(
                **change.model_dump(),
                previous=current.format,
                expires_at=min(expiry, now + APPROVAL_SECONDS),
                idempotency_key=secrets.token_hex(16),
            )
            db.execute(
                """INSERT INTO approvals
                    (idempotency_key, session_digest, actor, action, target, revision,
                     previous, proposed, expires_at, outcome)
                   VALUES (:idempotency_key, :session, :actor, :action, :target, :revision,
                           :previous, :proposed, :expires_at, 'pending')""",
                {**preview.model_dump(), "session": session, "actor": actor},
            )
            return preview

    def decide(self, token: str, decision: Decision) -> Setting:
        session = digest(token)
        with self.store.transaction() as db:
            now = int(self.clock.now().timestamp())
            preview = decision.preview
            actor = _authorize(db, session, preview, now)
            current = _current(db, actor)
            if preview.expires_at <= now or current.revision != preview.revision:
                raise Conflict
            if current.format != preview.previous or current.format == preview.proposed:
                raise Conflict
            # Consume exactly the server's pending preview inside the same write transaction.
            outcome = "applied" if decision.choice == "confirm" else "cancelled"
            claimed = db.execute(
                """UPDATE approvals SET outcome=:outcome
                   WHERE outcome='pending' AND idempotency_key=:idempotency_key
                   AND session_digest=:session AND actor=:actor AND action=:action
                   AND target=:target AND revision=:revision AND previous=:previous
                   AND proposed=:proposed AND expires_at=:expires_at""",
                {**preview.model_dump(), "session": session, "actor": actor, "outcome": outcome},
            )
            if claimed.rowcount != 1:
                raise Conflict
            if outcome == "cancelled":
                return current
            changed = db.execute(
                """UPDATE clock_settings SET format=?, revision=revision+1
                   WHERE target=? AND owner=? AND revision=?""",
                (preview.proposed, preview.target, actor, preview.revision),
            )
            if changed.rowcount != 1:
                raise Conflict
            db.execute(
                "UPDATE approvals SET outcome='stale' WHERE target=? AND outcome='pending'",
                (preview.target,),
            )
            return _current(db, actor)
