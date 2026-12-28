"""Pure availability checks. Instants are UTC and inputs include local civil dates."""

from datetime import UTC, date, datetime, timedelta

import pytest

from backend.planner import Busy, all_day, fit, free_intervals
from backend.profile import Preferences
from backend.providers import Window

MON = date(2026, 12, 28)
START = datetime(2026, 12, 28, 16, tzinfo=UTC)
M = timedelta(minutes=1)


def busy(start: int, end: int, owner: str | None = None) -> Busy:
    return Busy(start=START + start * M, end=START + end * M, owned_id=owner)


@pytest.mark.parametrize(
    ("minutes", "blocks", "offset"),
    [
        (128, (), 0),
        (150, (), 0),
        (151, (), None),
        (128, (busy(-45, -15),), 0),
        (128, (busy(-30, 0),), 15),
        (128, (busy(143, 200),), 0),
        (128, (busy(142, 200),), None),
        (128, (busy(-10, 200),), None),
        (128, (busy(-30, -1), busy(9, 45)), None),
    ],
)
def test_gap_only_applies_next_to_activities(minutes, blocks, offset):
    result = fit(Preferences(), START, MON, minutes, blocks, (), days=1)
    if offset is None:
        assert result is None
    else:
        assert result == Window(start=START + offset * M, end=START + (offset + minutes) * M)


def test_duplicate_owned_mirror_and_unrelated_overlap_leave_two_windows():
    plan = busy(50, 80, "ours")
    mirror = busy(50, 80, "ours")
    external = busy(60, 105)
    expected = [
        Window(start=START, end=START + 35 * M),
        Window(start=START + 120 * M, end=START + 150 * M),
    ]
    assert free_intervals(busy(0, 150), (external, mirror), (plan,), 15) == expected


def test_midnight_continuation_and_changing_zone_keep_the_same_instant():
    settings = Preferences(end="02:00")
    after_midnight = START + 155 * M
    slot = fit(settings, after_midnight, date(2026, 12, 29), 70, (busy(142, 160),), ())
    assert slot and slot.start == START + 175 * M
    west = Preferences(timezone="America/New_York")
    shifted = fit(west, START, MON, 128, (), (busy(0, 128),))
    assert shifted and shifted.start == datetime(2026, 12, 29, 2, 30, tzinfo=UTC)


@pytest.mark.parametrize(
    ("day", "opens", "closes", "length", "hour"),
    [
        (date(2026, 3, 8), "02:15", "04:00", 60, 7),
        (date(2026, 11, 1), "01:00", "01:30", 90, 5),
    ],
)
def test_gap_and_fold_use_elapsed_duration(day, opens, closes, length, hour):
    settings = Preferences(timezone="America/New_York", days=("Sun",), start=opens, end=closes)
    now = datetime.combine(day, datetime.min.time(), tzinfo=UTC)
    result = fit(settings, now, day, length, (), (), days=1)
    assert result and result.start.hour == hour and result.end - result.start == length * M
    assert fit(settings, now, day, length + 1, (), (), days=1) is None


def test_all_day_calendar_block_uses_exclusive_local_end_and_next_day():
    block = all_day(MON, MON + timedelta(days=1), "Asia/Kolkata")
    result = fit(Preferences(), START, MON, 128, (block,), ())
    assert result and result.start == START + timedelta(days=1)
    spring = all_day(date(2026, 3, 8), date(2026, 3, 9), "America/New_York")
    assert spring.end - spring.start == timedelta(hours=23)
