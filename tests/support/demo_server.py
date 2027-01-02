"""Isolated replay for Chromium and manual review. Uses only fictional profiles."""

import argparse
from datetime import UTC, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

import uvicorn

from backend.agenda import LocalCalendar
from backend.clock import ManualClock, SystemClock
from backend.demo import WEB_ORIGIN, create_demo
from backend.planner import Busy
from backend.storage import Database
from tests.support.movie_replay import Replay


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--scenario", choices=["demo", "movie", "booked", "providers"], default="demo"
    )
    parser.add_argument("--test-profile", type=Path)
    args = parser.parse_args()
    profile = args.test_profile
    if profile and (
        profile.name != "USER.example.md" or not profile.parent.name.startswith("afterhours-")
    ):
        parser.error("Expected a disposable Playwright example profile")
    with TemporaryDirectory() as root:
        # Playwright owns the temporary directory across backend restarts.
        folder = profile.parent if profile else Path(root)
        now = datetime(2026, 12, 28, 13, tzinfo=UTC)
        calendar = LocalCalendar(
            (Busy(start=now, end=now + timedelta(hours=6)),) if args.scenario == "booked" else ()
        )
        replay = Replay()
        replay.lose_connection = True
        app = create_demo(
            Database(folder, "demo"),
            SystemClock() if args.scenario == "demo" else ManualClock(now),
            calendar=calendar,
            sources=replay.sources() if args.scenario == "providers" else None,
            origin="http://127.0.0.1:3105" if profile else WEB_ORIGIN,
            profile_path=profile,
        )
        uvicorn.run(app, host="127.0.0.1", port=8000, access_log=False, proxy_headers=False)


if __name__ == "__main__":
    main()
