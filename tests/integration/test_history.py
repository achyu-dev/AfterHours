"""Clearing redacted activity must not change operational data or revive old references."""

from collections.abc import Generator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.clock import ManualClock
from backend.demo import COOKIE, create_demo
from backend.history import record_event
from backend.storage import Database
from tests.support.chat import connect, turn


@pytest.fixture
def store(tmp_path: Path) -> Database:
    return Database(tmp_path, "demo")


@pytest.fixture
def clock() -> ManualClock:
    return ManualClock(datetime(2026, 12, 26, 12, 0, tzinfo=UTC))


@pytest.fixture
def client(store: Database, clock: ManualClock) -> Generator[TestClient]:
    with connect(create_demo(store, clock)) as api:
        api.post("/local/workspace", json={}).raise_for_status()
        yield api


def preview(client: TestClient, scope: str):
    return client.post("/local/history/preview", json={"scope": scope}).json()["preview"]


def confirm(client: TestClient, proposal):
    return client.post("/local/history/decision", json={"choice": "confirm", "preview": proposal})


def test_clear_survives_restart_keeps_pending_and_invalidates_old_views(
    client: TestClient, store: Database, clock: ManualClock
):
    turn(client, 0, "plans").raise_for_status()
    turn(client, 1, "date", day="tomorrow").raise_for_status()
    timer = turn(client, 2, "timer", minutes=4).json()["pending"]
    listed = client.post("/local/history", json={"scope": "references"})
    assert "plan-screening" not in listed.text and timer["key"] not in listed.text
    assert listed.json()["entries"][0]["timestamp"] == int(clock.now().timestamp())
    clear = preview(client, "references")
    assert confirm(client, clear).json()["removed"] == 1
    assert confirm(client, clear).status_code == 409
    with connect(create_demo(store, clock)) as other:
        other.cookies.set(COOKIE, client.cookies[COOKIE])
        restored = other.post("/local/workspace", json={}).json()["conversation"]
        assert restored["selected"] is None and restored["day"] is None
        assert restored["pending"] == timer and restored["revision"] == 4
        assert turn(other, 3, "date", day="friday").status_code == 409
        running = turn(other, 4, "confirm", preview=timer).json()
        assert running["timer_until"] == int(clock.now().timestamp()) + 240
        stale = turn(other, 5, "text", text="move that to Friday").json()
        assert stale["reply"]["status"] == "clarification"
        assert other.post("/local/history", json={"scope": "references"}).json()["total"] == 0
        actions = other.post("/local/history", json={"scope": "actions"})
        assert "Session timer" in actions.text and timer["key"] not in actions.text
        assert confirm(other, preview(other, "actions")).json()["removed"] == 1
        state = other.post("/local/workspace", json={}).json()["conversation"]
        assert state["timer_until"] == running["timer_until"]
        assert turn(other, 5, "stop_timer").json()["pending"]["minutes"] == 0


def test_exact_preview_checks_scope_session_deadline_and_same_count_replacement(
    client: TestClient, store: Database, clock: ManualClock
):
    assert client.post("/local/history", json={"scope": "grants"}).status_code == 400
    turn(client, 0, "suggest").raise_for_status()
    clear = preview(client, "references")
    with connect(create_demo(store, clock)) as other:
        assert confirm(other, clear).status_code == 403
        other.post("/local/workspace", json={}).raise_for_status()
        assert confirm(other, clear).status_code == 409
    assert confirm(client, {**clear, "scope": "actions"}).status_code == 409
    turn(client, 1, "plans").raise_for_status()
    assert confirm(client, clear).status_code == 409
    clear = preview(client, "references")
    clock.advance(timedelta(minutes=5))
    assert confirm(client, clear).status_code == 409
    assert turn(client, 2, "date", day="tomorrow").json()["selected"]["item_id"] == "plan-screening"


def test_failed_delete_rolls_back_records_and_preview_then_recovers(
    client: TestClient, store: Database, clock: ManualClock
):
    now = int(clock.now().timestamp())
    with store.transaction() as db:
        for i in range(21):
            record_event(db, "notifications", "sent", now - i)
        db.execute("""CREATE TRIGGER fail_clear BEFORE DELETE ON event_history WHEN OLD.id=2
                      BEGIN SELECT RAISE(ABORT,'fictional internal failure'); END""")
    clear = preview(client, "notifications")
    failure = confirm(client, clear)
    assert failure.status_code == 503 and "internal failure" not in failure.text
    second = client.post("/local/history", json={"scope": "notifications", "page": 1}).json()
    assert second["total"] == 21 and second["entries"] == [
        {"summary": "Sent", "timestamp": now - 20, "deadline": False}
    ]
    with store.transaction() as db:
        db.execute("DROP TRIGGER fail_clear")
    assert confirm(client, clear).json()["removed"] == 21


def test_scoped_clear_preserves_live_records_grants_and_independent_work(
    client: TestClient, store: Database, clock: ManualClock
):
    live = Database(store.root, "live")
    live.initialize()
    now = int(clock.now().timestamp())
    with live.transaction() as db:
        record_event(db, "dismissals", "restored", now)
    with store.transaction() as db:
        # Stand-ins for future workers, independent of the display history.
        for table in ("plans", "subscriptions", "delivery_receipts", "pending_work"):
            db.execute(f"CREATE TABLE {table}(id TEXT PRIMARY KEY)")
            db.execute(f"INSERT INTO {table} VALUES('fictional-id')")
        record_event(db, "dismissals", "dismissed", now)
        record_event(db, "notifications", "failed", now)
    pending = turn(client, 0, "timer", minutes=2).json()["pending"]
    assert confirm(client, preview(client, "dismissals")).json()["removed"] == 1
    with store.transaction(write=False) as db:
        assert db.execute("SELECT scope FROM event_history").fetchall()[0][0] == "notifications"
        for table in ("plans", "subscriptions", "delivery_receipts", "pending_work"):
            assert db.execute(f"SELECT id FROM {table}").fetchone()[0] == "fictional-id"
        assert db.execute("SELECT count(*) FROM grants WHERE enabled=1").fetchone()[0] == 2
    with live.transaction(write=False) as db:
        assert db.execute("SELECT outcome FROM event_history").fetchone()[0] == "restored"
    assert turn(client, 1, "confirm", preview=pending).json()["timer_until"] == now + 120
