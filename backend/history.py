"""Review redacted local history. Only confirmed, unchanged snapshots can be cleared."""

import hashlib
import secrets
import sqlite3
from dataclasses import dataclass
from typing import Literal

from pydantic import Field

from backend.approvals import (
    ACTOR,
    AGENDA_ACTION,
    APPROVAL_SECONDS,
    TIMER_ACTION,
    Approvals,
    Conflict,
    Message,
    digest,
    require_session,
)
from backend.assistant import Context

type Scope = Literal["actions", "references", "dismissals", "notifications"]
PAGE_SIZE = 20


class Query(Message):
    scope: Scope
    page: int = Field(default=0, ge=0, le=1000000)


class Preview(Message):
    scope: Scope
    count: int = Field(gt=0)
    expires_at: int
    key: str = Field(pattern=r"^[a-f0-9]{32}$")


class Decision(Message):
    preview: Preview
    choice: Literal["confirm", "cancel"]


class Entry(Message):
    summary: str
    timestamp: int
    deadline: bool = False


class Listing(Message):
    temporary: bool
    mode: Literal["demo", "live"]
    scope: Scope
    page: int
    total: int
    entries: list[Entry]
    preview: Preview | None = None


class Outcome(Message):
    removed: int
    scope: Scope


# Keep pending approvals and delivery/dismissal deduplication outside all three queries.
ACTIONS = "actor=? AND outcome!='pending'"
REFERENCES = """session_digest IN (SELECT digest FROM sessions WHERE actor=?)
                AND json_array_length(state,'$.ids')>0"""


def rows(db: sqlite3.Connection, scope: Scope) -> sqlite3.Cursor:
    if scope == "actions":
        return db.execute(
            f"""SELECT idempotency_key, action, outcome, finished_at, expires_at,
                       CASE WHEN action='edit_local_agenda' THEN proposed END AS operation
                FROM approvals WHERE {ACTIONS}
                ORDER BY coalesce(finished_at, expires_at) DESC, rowid DESC""",
            (ACTOR,),
        )
    if scope == "references":
        return db.execute(
            f"""SELECT session_digest, revision, json_extract(state,'$.referenced_at') AS at,
                       json_extract(state,'$.references_until') AS deadline,
                       json_array_length(state,'$.ids') AS size
                FROM conversations WHERE {REFERENCES}
                ORDER BY coalesce(at,deadline) DESC, rowid DESC""",
            (ACTOR,),
        )
    return db.execute(
        """SELECT id,outcome,occurred_at FROM event_history WHERE scope=?
           ORDER BY occurred_at DESC,id DESC""",
        (scope,),
    )


def entry(scope: Scope, row: sqlite3.Row) -> Entry:
    if scope == "references":
        at = row["at"]
        size = row["size"]
        return Entry(
            summary=f"Conversation · {size} linked {'item' if size == 1 else 'items'}",
            timestamp=at if at is not None else row["deadline"],
            deadline=at is None,
        )
    if scope == "actions":
        action = {
            AGENDA_ACTION: "Local agenda",
            TIMER_ACTION: "Session timer",
            "set_clock_format": "Clock format",
        }.get(row["action"], "Local action")
        if row["action"] == AGENDA_ACTION:
            action = {
                "schedule": "Schedule film",
                "move": "Move plan",
                "cancel_plan": "Cancel plan",
                "save": "Save film",
                "dismiss": "Dismiss film",
            }.get(row["operation"], action)
        at = row["finished_at"]
        return Entry(
            summary=f"{action} · {row['outcome']}",
            timestamp=at if at is not None else row["expires_at"],
            deadline=at is None,
        )
    return Entry(summary=row["outcome"].capitalize(), timestamp=row["occurred_at"])


def snapshot(db: sqlite3.Connection, query: Query) -> tuple[list[Entry], int, str]:
    # Only the opaque fingerprint stays on the server. Never cache identifiers or prose.
    fingerprint = hashlib.sha256()
    entries = []
    total = 0
    start = query.page * PAGE_SIZE
    for total, row in enumerate(rows(db, query.scope), 1):
        fingerprint.update(repr(tuple(row)).encode())
        if start < total <= start + PAGE_SIZE:
            entries.append(entry(query.scope, row))
    return entries, total, fingerprint.hexdigest()


def remove(db: sqlite3.Connection, scope: Scope) -> int:
    if scope == "actions":
        # A cancelled plan is retained only with its terminal cancellation record.
        db.execute(
            """DELETE FROM plans WHERE owner=? AND status='cancelled'
            AND id IN (SELECT previous FROM approvals WHERE actor=? AND action=?
                         AND proposed='cancel_plan' AND outcome='applied')""",
            (ACTOR, ACTOR, AGENDA_ACTION),
        )
        return db.execute(f"DELETE FROM approvals WHERE {ACTIONS}", (ACTOR,)).rowcount
    if scope == "references":
        targets = db.execute(
            f"SELECT session_digest,revision,state FROM conversations WHERE {REFERENCES}", (ACTOR,)
        ).fetchall()
        for row in targets:
            state = Context.model_validate_json(row["state"])
            state.forget()
            # Older timer previews used the conversation revision. Preserve the exact
            # proposal while invalidating every previously issued conversation revision.
            if state.pending and state.pending_revision is None:
                state.pending_revision = row["revision"]
            db.execute(
                "UPDATE conversations SET state=?, revision=revision+1 WHERE session_digest=?",
                (state.model_dump_json(), row["session_digest"]),
            )
        return len(targets)
    return db.execute("DELETE FROM event_history WHERE scope=?", (scope,)).rowcount


@dataclass(frozen=True)
class History:
    policy: Approvals
    temporary: bool = False

    def inspect(self, token: str, query: Query, *, preview: bool = False) -> Listing:
        session = digest(token)
        with self.policy.store.transaction(write=preview) as db:
            now = int(self.policy.clock.now().timestamp())
            expires = require_session(db, session, now)
            entries, total, fingerprint = snapshot(db, query)
            proposed = None
            if preview:
                if not total:
                    raise Conflict
                proposed = Preview(
                    scope=query.scope,
                    count=total,
                    key=secrets.token_hex(16),
                    expires_at=min(expires, now + APPROVAL_SECONDS),
                )
                db.execute(
                    """INSERT INTO history_previews VALUES(?,?,?,?,?,?)
                       ON CONFLICT(session_digest,scope) DO UPDATE SET key=excluded.key,
                       fingerprint=excluded.fingerprint, count=excluded.count,
                       expires_at=excluded.expires_at""",
                    (proposed.key, session, query.scope, fingerprint, total, proposed.expires_at),
                )
            return Listing(
                mode=self.policy.store.mode,
                temporary=self.temporary,
                scope=query.scope,
                page=query.page,
                total=total,
                entries=entries,
                preview=proposed,
            )

    def decide(self, token: str, decision: Decision) -> Outcome:
        session = digest(token)
        p = decision.preview
        with self.policy.store.transaction() as db:
            now = int(self.policy.clock.now().timestamp())
            require_session(db, session, now)
            match = db.execute(
                """DELETE FROM history_previews WHERE key=? AND session_digest=?
                   AND scope=? AND count=? AND expires_at=? RETURNING fingerprint""",
                (p.key, session, p.scope, p.count, p.expires_at),
            ).fetchone()
            if not match:
                raise Conflict
            if decision.choice == "cancel":
                return Outcome(removed=0, scope=p.scope)
            _, count, current = snapshot(db, Query(scope=p.scope))
            if now >= p.expires_at or count != p.count or current != match[0]:
                raise Conflict
            if remove(db, p.scope) != count:
                raise Conflict
            return Outcome(removed=count, scope=p.scope)
