import sqlite3
from pathlib import Path

import pytest

from backend import storage
from backend.storage import Database


def test_upgrade_keeps_rows_across_reopen_and_isolates_modes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = Database(tmp_path, "demo")
    with monkeypatch.context() as patch:
        patch.setattr(storage, "MIGRATIONS", storage.MIGRATIONS[:1])
        store.initialize()
        with store.transaction() as db:
            db.execute("INSERT INTO sessions VALUES ('fictional','local',123)")
    store.initialize()
    reopened = Database(tmp_path, "demo")
    reopened.initialize()
    with reopened.transaction(write=False) as db:
        assert db.execute("PRAGMA user_version").fetchone()[0] == len(storage.MIGRATIONS)
        assert db.execute("SELECT actor FROM sessions").fetchone()[0] == "local"
        assert db.execute("SELECT count(*) FROM approvals").fetchone()[0] == 0
    live = Database(tmp_path, "live")
    live.initialize()
    with live.transaction(write=False) as db:
        assert db.execute("SELECT count(*) FROM sessions").fetchone()[0] == 0
        assert db.execute("SELECT count(*) FROM grants").fetchone()[0] == 0


def test_failed_upgrade_rolls_back_data_schema_and_version(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = Database(tmp_path, "demo")
    store.initialize()
    bad = (
        ("CREATE TABLE partial (value TEXT)", "INSERT INTO sessions VALUES ('a','b',0)"),
        ("INSERT INTO missing_table VALUES (1)",),
    )
    with monkeypatch.context() as patch:
        patch.setattr(storage, "MIGRATIONS", storage.MIGRATIONS + bad)
        with pytest.raises(sqlite3.OperationalError):
            store.initialize()
    store.initialize()
    with store.transaction(write=False) as db:
        assert db.execute("SELECT name FROM sqlite_schema WHERE name='partial'").fetchone() is None
        assert db.execute("SELECT count(*) FROM sessions").fetchone()[0] == 0
        assert db.execute("PRAGMA user_version").fetchone()[0] == len(storage.MIGRATIONS)


def test_contending_writer_cannot_observe_or_commit_partial_state(tmp_path: Path) -> None:
    store = Database(tmp_path, "demo", timeout=0.01)
    store.initialize()
    with store.transaction() as db:
        db.execute("INSERT INTO sessions VALUES ('first','local',1)")
        with store.transaction(write=False) as reader:
            assert reader.execute("SELECT count(*) FROM sessions").fetchone()[0] == 0
        with pytest.raises(sqlite3.OperationalError, match="locked"), store.transaction() as other:
            other.execute("INSERT INTO sessions VALUES ('second','local',2)")
    with store.transaction() as db:
        assert [row[0] for row in db.execute("SELECT digest FROM sessions")] == ["first"]
        db.execute("PRAGMA user_version=999")
    with pytest.raises(RuntimeError, match="Unsupported"):
        store.initialize()


def test_linked_demo_cannot_open_live_store(tmp_path: Path) -> None:
    live = Database(tmp_path, "live")
    live.initialize()
    (tmp_path / "demo").symlink_to(live.path.parent, target_is_directory=True)
    with pytest.raises(ValueError, match="linked"):
        Database(tmp_path, "demo").initialize()
