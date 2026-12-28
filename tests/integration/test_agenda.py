"""The local plan and the approval commit together in the real migrated store."""

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.agenda import LocalCalendar
from backend.approvals import AGENDA_ACTION
from backend.clock import ManualClock
from backend.demo import create_demo
from backend.planner import Busy
from backend.storage import Database
from tests.support.chat import connect, turn

NOW = datetime(2026, 12, 28, 13, tzinfo=UTC)
CLUE = "Can you tell me a detective movie starring the guy who plays Iron Man?"


@pytest.fixture
def store(tmp_path: Path) -> Database:
    return Database(tmp_path, "demo")


def start(client: TestClient):
    client.post("/local/workspace", json={}).raise_for_status()
    result = turn(client, 0, "text", text=CLUE).json()
    assert result["reply"]["items"][0]["movie"]["title"] == "Sherlock Holmes"
    turn(client, 1, "text", text="the first one").raise_for_status()
    response = turn(client, 2, "text", text="Can I watch it tonight?").json()
    assert not response["plans"]
    return response["proposal"]


def test_competing_confirmations_persist_one_plan_and_preserve_it_across_history_clear(
    store: Database,
):
    clock = ManualClock(NOW)
    with connect(create_demo(store, clock)) as api:
        p = start(api)
        assert "21:30–23:38" in p["when"]

        def confirm(_):
            return turn(api, 3, "confirm_movie", key=p["key"]).status_code

        with ThreadPoolExecutor(max_workers=2) as pool:
            assert sorted(pool.map(confirm, range(2))) == [200, 409]
        for scope in ("actions", "references"):
            preview = api.post("/local/history/preview", json={"scope": scope}).json()["preview"]
            api.post(
                "/local/history/decision", json={"preview": preview, "choice": "confirm"}
            ).raise_for_status()
        assert (
            turn(api, 5, "text", text="the first one").json()["reply"]["status"] == "clarification"
        )
    with connect(create_demo(store, clock)) as reopened:
        state = reopened.post("/local/workspace", json={}).json()["conversation"]
        (plan,) = state["plans"]
        assert "21:30–23:38" in plan["when"]
        move = turn(reopened, 0, "move_plan", plan_id=plan["id"], revision_of_plan=1)
        assert move.status_code == 400
        move = turn(
            reopened, 0, "move_plan", plan_id=plan["id"], plan_revision=1, day="tomorrow"
        ).json()
        changed = turn(reopened, 1, "confirm_movie", key=move["proposal"]["key"]).json()["plans"][0]
        assert changed["revision"] == 2 and "Tue 29" in changed["when"]
        assert (
            turn(reopened, 2, "cancel_plan", plan_id=plan["id"], plan_revision=1).status_code == 409
        )
        cancel = turn(reopened, 2, "cancel_plan", plan_id=plan["id"], plan_revision=2).json()
        assert not turn(reopened, 3, "confirm_movie", key=cancel["proposal"]["key"]).json()["plans"]

        history = reopened.post("/local/history", json={"scope": "actions"})
        assert "Cancel plan" in history.text and "Holmes" not in history.text
        clear = reopened.post("/local/history/preview", json={"scope": "actions"}).json()["preview"]
        reopened.post(
            "/local/history/decision", json={"choice": "confirm", "preview": clear}
        ).raise_for_status()
        with store.transaction(write=False) as db:
            assert db.execute("SELECT count(*) FROM plans").fetchone()[0] == 0


@pytest.mark.parametrize("failure", ["booked", "unreadable", "revoked", "storage", "expired"])
def test_confirmation_rechecks_and_rolls_back(store: Database, failure: str):
    clock = ManualClock(NOW)
    cal = LocalCalendar()
    with connect(create_demo(store, clock, calendar=cal)) as client:
        preview = start(client)
        if failure == "booked":
            cal.busy = (Busy(start=NOW, end=NOW + timedelta(hours=6)),)
        elif failure == "unreadable":
            cal.busy = None
        elif failure == "expired":
            clock.advance(timedelta(minutes=5))
        elif failure == "revoked":
            with store.transaction() as db:
                db.execute("UPDATE grants SET enabled=0 WHERE action=?", (AGENDA_ACTION,))
        else:
            with store.transaction() as db:
                db.execute("""CREATE TRIGGER stop_plan BEFORE INSERT ON plans
                    BEGIN SELECT RAISE(ABORT,'synthetic failure'); END""")
        result = turn(client, 3, "confirm_movie", key=preview["key"])
        if failure == "unreadable":
            assert "unverified" in result.json()["reply"]["message"]
        else:
            assert result.status_code == {"storage": 503, "revoked": 403}.get(failure, 409)
        with store.transaction(write=False) as db:
            assert db.execute("SELECT count(*) FROM plans").fetchone()[0] == 0
            assert db.execute("SELECT outcome FROM approvals").fetchone()[0] == "pending"


def test_replacement_is_bound_and_active_dismissal_outlives_display_history(store: Database):
    with connect(create_demo(store, ManualClock(NOW))) as client:
        first = start(client)
        later = turn(client, 3, "another").json()["proposal"]
        assert later["starts"] > first["starts"]
        assert turn(client, 4, "confirm_movie", key=first["key"]).status_code == 409
        dismissal = turn(client, 4, "dismiss").json()["proposal"]
        turn(client, 5, "confirm_movie", key=dismissal["key"]).raise_for_status()
        p = client.post("/local/history/preview", json={"scope": "dismissals"}).json()["preview"]
        client.post(
            "/local/history/decision", json={"choice": "confirm", "preview": p}
        ).raise_for_status()
        results = turn(client, 6, "text", text=CLUE).json()["reply"]["items"]
        assert [i["item_id"] for i in results] == ["shadows"]
        assert client.post("/local/history", json={"scope": "dismissals"}).json()["total"] == 0


def test_different_sessions_cannot_confirm_overlapping_movies(store: Database):
    clock = ManualClock(NOW)
    with connect(create_demo(store, clock)) as first, connect(create_demo(store, clock)) as second:
        p = start(first)
        second.post("/local/workspace", json={}).raise_for_status()
        turn(second, 0, "text", text="Detective film starring Mira Sol").raise_for_status()
        turn(second, 1, "text", text="first").raise_for_status()
        other = turn(second, 2, "watch").json()["proposal"]
        assert other["starts"] == p["starts"]
        turn(first, 3, "confirm_movie", key=p["key"]).raise_for_status()
        assert turn(second, 3, "confirm_movie", key=other["key"]).status_code == 409
        alternative = turn(second, 3, "another").json()
        assert alternative["proposal"]["starts"] > p["ends"]
        assert len(alternative["plans"]) == 1


def test_pending_plan_keeps_its_exact_approval_when_references_are_cleared(store: Database):
    with connect(create_demo(store, ManualClock(NOW))) as client:
        p = start(client)
        clear = client.post("/local/history/preview", json={"scope": "references"}).json()[
            "preview"
        ]
        client.post(
            "/local/history/decision", json={"choice": "confirm", "preview": clear}
        ).raise_for_status()
        state = client.post("/local/workspace", json={}).json()["conversation"]
        assert state["proposal"] == p and state["selected"] is None
        assert turn(client, 3, "confirm_movie", key=p["key"]).status_code == 409
        plan = turn(client, 4, "confirm_movie", key=p["key"]).json()["plans"][0]
        assert plan["when"] == p["when"]
        assert turn(client, 5, "text", text="first").json()["reply"]["status"] == "clarification"
