"""Read a small Markdown subset. Never pass raw sections to the browser or policy."""

import os
import re
import stat
from dataclasses import dataclass
from pathlib import Path
from threading import Lock
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator

DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
MAX_BYTES = 65536


class Preferences(BaseModel):
    model_config = ConfigDict(frozen=True, strict=True, hide_input_in_errors=True)
    city: str = "Bengaluru"
    timezone: str = "Asia/Kolkata"
    interests: tuple[str, ...] = ("Technology",)
    modes: tuple[str, ...] = ("Movies", "Books", "Albums")
    prefer_unwatched: bool = True
    prefer_local: bool = True
    days: tuple[str, ...] = DAYS[:5]
    start: str = "21:30"
    end: str = "00:00"
    gap_minutes: int = Field(default=15, ge=0, le=240)
    free_events_only: bool = True
    event_topics: tuple[str, ...] = ("Technology",)
    avoid_spoilers: bool = True
    ask_before_changes: bool = True

    @field_validator("timezone")
    @classmethod
    def valid_zone(cls, value: str) -> str:
        try:
            ZoneInfo(value)
        except ZoneInfoNotFoundError, ValueError, OSError:
            raise ValueError("Invalid timezone") from None
        return value

    @field_validator("start", "end")
    @classmethod
    def valid_time(cls, value: str) -> str:
        if not re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", value):
            raise ValueError("Invalid clock time")
        return value

    @model_validator(mode="after")
    def valid_window(self) -> Preferences:
        if self.start == self.end or not set(self.days) <= set(DAYS):
            raise ValueError("Invalid schedule")
        return self


class Settings(BaseModel):
    values: Preferences
    warnings: tuple[str, ...]
    source: str
    status: str


@dataclass(frozen=True)
class Parsed:
    values: Preferences
    warnings: tuple[str, ...]
    unknown: tuple[str, ...]


SECTIONS = {
    "location": ("city", "timezone"),
    "timezone": ("timezone",),
    "interests": ("interests",),
    "entertainment": ("modes", "prefer_local", "prefer_unwatched"),
    "schedule": ("days", "start", "end", "gap_minutes"),
    "preferences": ("free_events_only", "event_topics", "avoid_spoilers"),
    "permissions": ("ask_before_changes",),
}


def parse_profile(text: str) -> Parsed:
    fields: dict[str, object] = {}
    warnings: list[str] = []
    unknown: list[str] = []
    interests: list[str] = []
    section = ""
    for raw in text.splitlines():
        line = raw.strip()
        heading = re.fullmatch(r"#{1,6}\s+(.+)", line)
        if heading:
            section = heading[1].strip().casefold()
            if section not in SECTIONS:
                unknown.append(raw)
            continue
        if section not in SECTIONS:
            unknown.append(raw)
            continue
        if not line:
            continue
        bullet = re.fullmatch(r"[-*+]\s+(.+)", line)
        if not bullet:
            warnings.append("Skipped text outside a settings bullet.")
            continue
        label, colon, value = bullet[1].partition(":")
        if not colon and section == "interests":
            interests.append(label.strip())
            continue
        if not colon and section in {"timezone", "location"}:
            value, label = label, "timezone" if section == "timezone" else "city"
        key = label.strip().casefold().replace(" ", "_")
        value = value.strip()
        if section == "permissions":
            if key != "ask_before_changes" or value.casefold() != "yes":
                warnings.append("Permission request ignored. Only application grants apply.")
            fields["ask_before_changes"] = True
            continue
        if key not in SECTIONS[section]:
            warnings.append("Skipped an unknown setting.")
            continue
        if key in fields or not value:
            raise ValueError("Duplicate or empty setting")
        if key in ("days", "event_topics", "modes", "interests"):
            fields[key] = tuple(part.strip() for part in value.split(","))
        elif key == "gap_minutes":
            fields[key] = int(value)
        elif key in ("prefer_unwatched", "prefer_local", "free_events_only", "avoid_spoilers"):
            if value.casefold() not in {"yes", "no"}:
                raise ValueError("Use yes or no")
            fields[key] = value.casefold() == "yes"
        else:
            fields[key] = value
    if interests:
        fields["interests"] = tuple(interests)
    if not fields or set(fields) == {"ask_before_changes"}:
        raise ValueError("No recognized preferences")
    for value in fields.values():
        if isinstance(value, tuple) and len(value) > 20:
            raise ValueError("Too many items")
        for item in value if isinstance(value, tuple) else (value,):
            if isinstance(item, str) and (not item or len(item) > 100 or not item.isprintable()):
                raise ValueError("Invalid text")
    missing = [key.replace("_", " ") for key in Preferences.model_fields if key not in fields]
    if missing:
        warnings.append("Using defaults for " + ", ".join(missing) + ".")
    return Parsed(
        Preferences.model_validate(fields), tuple(dict.fromkeys(warnings)), tuple(unknown)
    )


def read_markdown(path: Path) -> str:
    # Never follow a profile link to a different private file or block on a pipe.
    if path.is_symlink() or not path.is_file():
        raise ValueError("Expected a regular profile")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(path, flags), "rb") as file:
        info = os.fstat(file.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError("Expected a single regular file")
        data = file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("Profile too large")
    return data.decode("utf-8-sig")


class Profiles:
    def __init__(self, path: Path):
        self.path = path
        self._lock = Lock()
        self._last: Parsed | None = None
        self._settings: Settings | None = None

    def get(self, *, reload: bool = False) -> Settings:
        with self._lock:
            if self._settings is not None and not reload:
                return self._settings
            try:
                parsed = parse_profile(read_markdown(self.path))
            except (OSError, ValueError) as exc:
                field = ""
                if isinstance(exc, ValidationError):
                    location = exc.errors(include_input=False)[0]["loc"]
                    field = str(location[0]) if location else "schedule"
                status = "last valid" if self._last else "defaults"
                warning = f"Invalid {field}." if field else "Profile unavailable or invalid."
                values = self._last.values if self._last else Preferences()
                warnings = (warning + f" Keeping {status} settings.",)
            else:
                status, values, warnings = "loaded", parsed.values, parsed.warnings
                self._last = parsed
            self._settings = Settings(
                values=values, warnings=warnings, source=self.path.name, status=status
            )
            return self._settings
