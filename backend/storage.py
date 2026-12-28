"""One local SQLite file per mode. Keep external work outside transactions."""

import sqlite3
from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

# Append migrations. Execute statements individually to preserve the outer transaction.
MIGRATIONS = (
    (
        """CREATE TABLE sessions (
            digest TEXT PRIMARY KEY NOT NULL,
            actor TEXT NOT NULL,
            expires_at INTEGER NOT NULL
        ) STRICT""",
    ),
    (
        """CREATE TABLE grants (
            actor TEXT NOT NULL, action TEXT NOT NULL, target TEXT NOT NULL,
            enabled INTEGER NOT NULL CHECK(enabled IN (0,1)),
            PRIMARY KEY (actor, action, target)
        ) STRICT""",
        """CREATE TABLE clock_settings (
            target TEXT PRIMARY KEY NOT NULL, owner TEXT NOT NULL,
            format TEXT NOT NULL CHECK(format IN ('12h','24h')),
            revision INTEGER NOT NULL CHECK(revision >= 0)
        ) STRICT""",
        """CREATE TABLE approvals (
            idempotency_key TEXT PRIMARY KEY NOT NULL,
            session_digest TEXT NOT NULL, actor TEXT NOT NULL,
            action TEXT NOT NULL, target TEXT NOT NULL, revision INTEGER NOT NULL,
            previous TEXT NOT NULL, proposed TEXT NOT NULL, expires_at INTEGER NOT NULL,
            outcome TEXT NOT NULL CHECK(outcome IN
                ('pending','applied','cancelled','revoked','expired','stale'))
        ) STRICT""",
        "CREATE INDEX pending_by_target ON approvals(target) WHERE outcome = 'pending'",
    ),
    (
        """CREATE TABLE conversations (
            session_digest TEXT PRIMARY KEY REFERENCES sessions(digest) ON DELETE CASCADE,
            revision INTEGER NOT NULL, state TEXT NOT NULL
        ) STRICT""",
    ),
    (
        "ALTER TABLE approvals ADD COLUMN finished_at INTEGER",
        """CREATE TABLE event_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            scope TEXT NOT NULL CHECK(scope IN ('dismissals','notifications')),
            outcome TEXT NOT NULL CHECK(
                (scope='dismissals' AND outcome IN ('dismissed','restored')) OR
                (scope='notifications' AND outcome IN ('sent','failed','skipped'))),
            occurred_at INTEGER NOT NULL
        ) STRICT""",
        """CREATE TABLE history_previews (
            key TEXT PRIMARY KEY NOT NULL,
            session_digest TEXT NOT NULL REFERENCES sessions(digest) ON DELETE CASCADE,
            scope TEXT NOT NULL, fingerprint TEXT NOT NULL, count INTEGER NOT NULL,
            expires_at INTEGER NOT NULL, UNIQUE(session_digest,scope)
        ) STRICT""",
    ),
    (
        """CREATE TABLE plans (
            id TEXT PRIMARY KEY, owner TEXT NOT NULL, revision INTEGER NOT NULL,
            item_id TEXT NOT NULL, movie TEXT NOT NULL, reason TEXT NOT NULL,
            starts INTEGER NOT NULL, ends INTEGER NOT NULL CHECK(ends>starts),
            zone TEXT NOT NULL, gap INTEGER NOT NULL, confirmed_at INTEGER NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('confirmed','cancelled')),
            sync_status TEXT NOT NULL CHECK(sync_status='local')
        ) STRICT""",
        """CREATE UNIQUE INDEX active_movie ON plans(owner,item_id)
            WHERE status='confirmed'""",
        """CREATE TABLE movie_choices (
             item_id TEXT NOT NULL, owner TEXT NOT NULL,
             status TEXT NOT NULL CHECK(status IN ('saved','dismissed')),
             saved_movie TEXT, PRIMARY KEY(owner,item_id)
        ) STRICT""",
    ),
)


@dataclass(frozen=True)
class Database:
    root: Path
    mode: Literal["live", "demo"]
    timeout: float = 1.0

    @property
    def path(self) -> Path:
        if self.mode not in ("live", "demo"):
            raise ValueError("Unknown database mode")
        return self.root / self.mode / "afterhours.sqlite3"

    @contextmanager
    def transaction(self, *, write: bool = True) -> Generator[sqlite3.Connection]:
        path = self.path
        if self.root.is_symlink() or path.parent.is_symlink() or path.is_symlink():
            raise ValueError("Refusing a linked store")
        if path.exists() and path.stat().st_nlink != 1:
            raise ValueError("Refusing a linked store")
        db = sqlite3.connect(path, timeout=self.timeout, autocommit=True)
        db.row_factory = sqlite3.Row
        try:
            db.execute("PRAGMA foreign_keys = ON")
            if not write:
                db.execute("PRAGMA query_only = ON")
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield db
            db.execute("COMMIT")
        finally:
            if db.in_transaction:
                db.execute("ROLLBACK")
            db.close()

    def initialize(self) -> None:
        if self.root.is_symlink():
            raise ValueError("Refusing a linked store")
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with self.transaction() as db:
            current = db.execute("PRAGMA user_version").fetchone()[0]
            if not 0 <= current <= len(MIGRATIONS):
                raise RuntimeError("Unsupported database version")
            for version, statements in enumerate(MIGRATIONS[current:], start=current + 1):
                for statement in statements:
                    db.execute(statement)
                db.execute(f"PRAGMA user_version = {version}")


def record_event(
    db: sqlite3.Connection, scope: Literal["dismissals", "notifications"], outcome: str, now: int
) -> None:
    """Called by trusted producers inside their own transaction. No message or target."""
    db.execute(
        "INSERT INTO event_history(scope,outcome,occurred_at) VALUES(?,?,?)", (scope, outcome, now)
    )
