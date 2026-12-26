"""UTC instants for both request handlers and background work."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Protocol
from zoneinfo import ZoneInfo


def utc(instant: datetime) -> datetime:
    if instant.utcoffset() is None:
        raise ValueError("An instant needs a UTC offset")
    return instant.astimezone(UTC)


def local_time(instant: datetime, zone: str) -> datetime:
    return utc(instant).astimezone(ZoneInfo(zone))


class Clock(Protocol):
    def now(self) -> datetime: ...


class SystemClock:
    def now(self) -> datetime:
        return datetime.now(UTC)


@dataclass
class ManualClock:
    instant: datetime

    def __post_init__(self) -> None:
        self.instant = utc(self.instant)

    def now(self) -> datetime:
        return self.instant

    def advance(self, delta: timedelta) -> None:
        if delta < timedelta():
            raise ValueError("Advance must be nonnegative")
        self.instant += delta
