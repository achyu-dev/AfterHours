"""Half-open intervals in UTC. Wall times belong only to window boundaries and display."""

from collections.abc import Iterable
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from backend.clock import utc
from backend.profile import DAYS, Preferences
from backend.providers import Window

MINUTE = timedelta(minutes=1)


class Busy(Window):
    # Assigned by a trusted adapter only for a known app-owned calendar mirror.
    owned_id: str | None = None


def boundary(day: date, wall: time, zone: ZoneInfo, *, closing: bool = False) -> datetime:
    """Use both folds of repeated time. Advance missing boundaries to the first real minute."""
    local = datetime.combine(day, wall)
    for _ in range(1441):
        options = []
        for fold in (0, 1):
            instant = local.replace(tzinfo=zone, fold=fold).astimezone(UTC)
            if instant.astimezone(zone).replace(tzinfo=None) == local:
                options.append(instant)
        if options:
            return max(options) if closing else min(options)
        local += MINUTE
    raise ValueError("No valid local time")


def all_day(first: date, until: date, timezone: str) -> Busy:
    zone = ZoneInfo(timezone)
    return Busy(start=boundary(first, time.min, zone), end=boundary(until, time.min, zone))


def free_intervals(
    window: Window, busy: Iterable[Busy], plans: Iterable[Busy], gap: int
) -> list[Window]:
    """Subtract the union of padded activities. Never pad a preference boundary."""
    owned = list(plans)
    known = {(p.owned_id, utc(p.start), utc(p.end)) for p in owned if p.owned_id}
    external = [b for b in busy if (b.owned_id, utc(b.start), utc(b.end)) not in known]
    pad = MINUTE * gap
    start, end = utc(window.start), utc(window.end)
    result = []
    for event in sorted([*owned, *external], key=lambda event: utc(event.start)):
        before, after = utc(event.start) - pad, utc(event.end) + pad
        if before >= end:
            break
        if before > start:
            result.append(Window(start=start, end=before))
        start = max(start, after)
        if start >= end:
            break
    if start < end:
        result.append(Window(start=start, end=end))
    return result


def fit(
    settings: Preferences,
    now: datetime,
    requested: date,
    minutes: int,
    busy: tuple[Busy, ...],
    plans: tuple[Busy, ...],
    *,
    days: int = 15,
) -> Window | None:
    zone = ZoneInfo(settings.timezone)
    opens, closes = time.fromisoformat(settings.start), time.fromisoformat(settings.end)
    instant = utc(now)
    today = instant.astimezone(zone).date()
    # A window opened yesterday can still be active in the early morning.
    previous = closes < opens and requested == today and instant.astimezone(zone).time() < closes
    for offset in range(-int(previous), days):
        day = requested + timedelta(days=offset)
        if DAYS[day.weekday()] not in settings.days:
            continue
        start = max(instant, boundary(day, opens, zone))
        end = boundary(day + timedelta(days=int(closes <= opens)), closes, zone, closing=True)
        if start >= end:
            continue
        for interval in free_intervals(
            Window(start=start, end=end), busy, plans, settings.gap_minutes
        ):
            candidate = interval.start.replace(second=0, microsecond=0)
            if candidate < interval.start:
                candidate += MINUTE
            finish = candidate + MINUTE * minutes
            if finish <= interval.end:
                return Window(start=candidate, end=finish)
    return None
