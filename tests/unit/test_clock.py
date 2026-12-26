from datetime import UTC, datetime, timedelta, timezone

import pytest

from backend.clock import ManualClock, local_time


def test_clock_advances_through_midnight_in_the_display_zone() -> None:
    clock = ManualClock(
        datetime(2026, 12, 31, 23, 55, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    )
    clock.advance(timedelta(minutes=10))
    assert clock.now() == datetime(2026, 12, 31, 18, 35, tzinfo=UTC)
    assert local_time(clock.now(), "Asia/Kolkata").isoformat() == "2027-01-01T00:05:00+05:30"


def test_fall_back_preserves_distinct_instants_and_rejects_naive_input() -> None:
    clock = ManualClock(datetime(2026, 11, 1, 5, 30, tzinfo=UTC))
    first = local_time(clock.now(), "America/New_York")
    clock.advance(timedelta(hours=1))
    second = local_time(clock.now(), "America/New_York")
    assert first.hour == second.hour == 1
    assert first.fold == 0 and second.fold == 1
    with pytest.raises(ValueError):
        ManualClock(datetime(2026, 1, 1))
