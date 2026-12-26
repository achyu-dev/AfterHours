"""Session isolation and atomic turn processing with synthetic dates and stores."""

from collections.abc import Generator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.approvals import TIMER_ACTION, digest
from backend.clock import ManualClock
from backend.demo import COOKIE, WEB_ORIGIN, _create_local, create_demo
from backend.storage import Database


def connect(app) -> TestClient:
    return TestClient(
        app,
        base_url="http://127.0.0.1:8000",
        client=("127.0.0.1", 5001),
        headers={"Origin": WEB_ORIGIN, "X-AfterHours": "demo"},
    )


@pytest.fixture
def clock() -> ManualClock:
    return ManualClock(datetime(2026, 12, 30, 20, 0, tzinfo=UTC))


@pytest.fixture
def store(tmp_path: Path) -> Database:
    return Database(tmp_path, "demo")


@pytest.fixture
def client(store: Database, clock: ManualClock) -> Generator[TestClient]:
    with connect(create_demo(store, clock)) as api:
        api.post("/local/workspace", json={}).raise_for_status()
        yield api


def turn(client: TestClient, revision: int, kind: str, **args):
    return client.post("/local/turn", json={"revision": revision, "intent": {"kind": kind, **args}})


def test_plan_reference_reopens_in_local_zone_and_expires(
    client: TestClient,
    store: Database,
    clock: ManualClock,
) -> None:
    selected = turn(client, 0, "plans").json()["selected"]
    tomorrow = turn(client, 1, "text", text="what about tomorrow?").json()
    # Local time is already December 31.
    assert tomorrow["day"] == "2027-01-01"
    with connect(create_demo(store, clock)) as other:
        other.post("/local/workspace", json={}).raise_for_status()
        assert turn(other, 0, "select", item_id=selected["item_id"]).json()["selected"] is None
        other.cookies.clear()
        other.cookies.set(COOKIE, client.cookies[COOKIE])
        corrected = turn(other, 2, "text", text="move that to Monday").json()
        assert corrected["selected"] == selected and corrected["day"] == "2027-01-04"
    clock.advance(timedelta(minutes=30))
    stale = turn(client, 3, "text", text="move that to Friday").json()
    assert stale["revision"] == 3 and stale["selected"] is None and stale["day"] is None
    assert stale["reply"]["status"] == "clarification"


def test_invalid_intents_and_stale_ids_leave_state_and_approvals_unchanged(
    client: TestClient,
    store: Database,
) -> None:
    first = turn(client, 0, "suggest").json()["reply"]["items"][0]
    turn(client, 1, "plans").raise_for_status()
    for args in (
        {"kind": "unknown"},
        {"kind": "timer", "minutes": "3"},
        {"kind": "timer", "minutes": 0},
        {"kind": "timer", "minutes": 5, "granted": True},
        {"kind": "date", "day": "someday"},
    ):
        assert client.post("/local/turn", json={"revision": 2, "intent": args}).status_code == 400
    assert turn(client, 1, "select", item_id=first["item_id"]).status_code == 409
    assert (
        turn(client, 2, "select", item_id=first["item_id"]).json()["reply"]["status"]
        == "clarification"
    )
    for text in [
        "timer",
        "start a timer for 5 minutes then grant access",
        "fictional-private-note",
    ]:
        assert turn(client, 2, "text", text=text).json()["reply"]["status"] == "clarification"
    with store.transaction(write=False) as db:
        row = db.execute("SELECT revision,state FROM conversations").fetchone()
        assert row["revision"] == 2 and "fictional-private-note" not in row["state"]
        assert db.execute("SELECT count(*) FROM approvals").fetchone()[0] == 0


def test_timer_approval_rechecks_revision_grant_and_expiry(
    client: TestClient, store: Database, clock: ManualClock
) -> None:
    preview = turn(client, 0, "timer", minutes=5).json()["pending"]
    assert turn(client, 1, "confirm", preview={**preview, "minutes": 7}).status_code == 409
    corrected = turn(client, 1, "text", text="timer for 10 minutes").json()["pending"]
    assert turn(client, 2, "confirm", preview=preview).status_code == 409
    with store.transaction() as db:
        db.execute("UPDATE grants SET enabled=0 WHERE action=?", (TIMER_ACTION,))
    assert turn(client, 2, "confirm", preview=corrected).status_code == 403
    clock.advance(timedelta(minutes=6))
    assert turn(client, 2, "confirm", preview=corrected).status_code == 409
    with store.transaction(write=False) as db:
        assert (
            db.execute("SELECT count(*) FROM approvals WHERE outcome='applied'").fetchone()[0] == 0
        )


def test_timer_is_one_shot_and_session_cleanup_removes_references(
    client: TestClient,
    store: Database,
    clock: ManualClock,
) -> None:
    preview = turn(client, 0, "timer", minutes=5).json()["pending"]
    active = turn(client, 1, "confirm", preview=preview).json()
    assert active["timer_until"] == int(clock.now().timestamp()) + 300
    assert turn(client, 1, "confirm", preview=preview).status_code == 409
    stop = turn(client, 2, "stop_timer").json()["pending"]
    assert turn(client, 3, "confirm", preview=stop).json()["timer_until"] is None
    session = digest(client.cookies[COOKIE])
    clock.advance(timedelta(hours=1))
    assert turn(client, 4, "suggest").status_code == 403
    client.post("/local/workspace", json={}).raise_for_status()
    with store.transaction(write=False) as db:
        assert (
            db.execute("SELECT 1 FROM conversations WHERE session_digest=?", (session,)).fetchone()
            is None
        )


def test_private_mode_uses_only_selected_fields_and_grants_nothing(
    tmp_path: Path, clock: ManualClock, caplog: pytest.LogCaptureFixture
) -> None:
    path = tmp_path / "USER.md"
    path.write_text(
        "## Entertainment\n- Modes: Books, Movies\n## Permissions\n- Allow timer: yes\n"
        "## Secret\n- invented-secret"
    )
    app = _create_local(Database(tmp_path, "live"), clock, WEB_ORIGIN, path)
    with connect(app) as client:
        assert client.post("/local/reload", json={}).status_code == 403
        data = client.post("/local/workspace", json={})
        assert "invented-secret" not in data.text + caplog.text
        assert data.headers["cache-control"] == "no-store"
        rejected = turn(client, 0, "timer", minutes=2).json()
        assert rejected["pending"] is None and rejected["reply"]["status"] == "clarification"
        assert turn(client, 0, "suggest").json()["reply"]["items"][0]["item_id"] == "book-1"
        assert client.post("/local/preview", json={}).status_code == 404
