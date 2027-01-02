"""Typed, closed provider boundary. Text in a result is data, never an instruction."""

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import timedelta
from typing import Annotated, Literal, Protocol, Self

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    ValidationError,
    field_validator,
    model_validator,
)

from backend.clock import Clock, utc

type Identifier = Annotated[str, Field(pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._:-]{0,127}$")]
type Text = Annotated[str, Field(min_length=1, max_length=2048, pattern=r"\S")]
type Minutes = Annotated[int, Field(gt=0, le=1440)]


class Contract(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        frozen=True,
        hide_input_in_errors=True,
        revalidate_instances="always",
    )


class Lookup(Contract):
    item_id: Identifier


class Window(Contract):
    start: AwareDatetime
    end: AwareDatetime

    @model_validator(mode="after")
    def chronological(self) -> Self:
        if utc(self.end) <= utc(self.start):
            raise ValueError("Invalid time interval")
        return self


class Audio(Contract):
    recording: Annotated[bytes, Field(min_length=1, max_length=16_000_000)]


class Notice(Contract):
    idempotency_key: Identifier
    message: Text


class Source(Contract):
    provider: Identifier
    item_id: Identifier
    attribution: Text
    url: HttpUrl | None = None
    observed_at: AwareDatetime

    @field_validator("observed_at")
    @classmethod
    def normalize_observation(cls, value: AwareDatetime) -> AwareDatetime:
        return utc(value)

    @field_validator("url")
    @classmethod
    def public_link(cls, url: HttpUrl | None) -> HttpUrl | None:
        if url and (url.scheme != "https" or url.username or url.password):
            raise ValueError("Expected a credential-free HTTPS source")
        return url


class Result(Contract):
    source: Source


class Movie(Result):
    title: Text
    runtime_minutes: Minutes


class LibraryState(Result):
    available: bool | None
    watched: bool | None


class Availability(Result):
    busy: tuple[Window, ...]


class Event(Result):
    title: Text
    when: Window


class Episode(Result):
    series: Text
    number: Annotated[int, Field(gt=0)]
    released_at: AwareDatetime


class Book(Result):
    title: Text
    author: Text


class Album(Result):
    title: Text
    artist: Text


class Transcript(Result):
    text: Text
    seconds: Annotated[float, Field(gt=0, le=3600, allow_inf_nan=False)]


class Delivery(Result):
    status: Literal["disabled", "accepted", "unknown"]


class Adapter[Q: Contract](Protocol):
    async def __call__(self, query: Q, /) -> object: ...


class ProviderFailure(Exception):
    """Only stable, public failure categories escape the boundary."""


class TransientError(Exception):
    """Adapters map a transient HTTP status or transport error here."""

    def __init__(self, status: int, retry_after: float = 0) -> None:
        self.status = status
        self.retry_after = retry_after


@dataclass(frozen=True)
class Observation[R: Result]:
    result: R
    age_seconds: int
    freshness: Literal["fresh", "stale"]


@dataclass(frozen=True)
class Endpoint[Q: Contract, R: Result]:
    provider: str
    request_type: type[Q]
    result_type: type[R]
    adapter: Adapter[Q] | None
    clock: Clock
    timeout: float = 2.0
    sleep: Callable[[float], Awaitable[None]] = asyncio.sleep

    def _observe(self, query: Q, raw: object, cached: bool = False) -> Observation[R]:
        result = self.result_type.model_validate(raw)
        source = result.source
        if source.provider != self.provider:
            raise ValueError("Wrong source")
        if isinstance(query, Lookup) and source.item_id != query.item_id:
            raise ValueError("Wrong item")
        age = utc(self.clock.now()) - utc(source.observed_at)
        if age < timedelta():
            raise ValueError("Future observation")
        stale = cached or age >= timedelta(minutes=15)
        return Observation(result, int(age.total_seconds()), "stale" if stale else "fresh")

    async def fetch(self, query: Q, *, cached: R | None = None) -> Observation[R]:
        try:
            query = self.request_type.model_validate(query)
        except ValidationError:
            raise ProviderFailure("invalid request") from None
        # A timeout during delivery may mean the provider already accepted the write.
        write = isinstance(query, Notice)
        adapter = self.adapter
        if adapter is not None:
            for attempt in range(2):
                delay = 0.25
                try:
                    async with asyncio.timeout(self.timeout):
                        raw = await adapter(query)
                    return self._observe(query, raw)
                except TimeoutError:
                    pass
                except TransientError as exc:
                    if exc.status not in (429, 502, 503, 504) or not 0 <= exc.retry_after <= 2:
                        break
                    delay = max(delay, exc.retry_after)
                except ValidationError, ValueError:
                    raise ProviderFailure(
                        "invalid response" if not write else "outcome unknown"
                    ) from None
                except Exception:
                    break
                if write or attempt:
                    break
                await self.sleep(delay)
        if write and adapter is not None:
            raise ProviderFailure("outcome unknown")
        # Never reuse personal transcripts, availability or delivery outcomes.
        if cached is not None and isinstance(query, Lookup):
            try:
                return self._observe(query, cached, cached=True)
            except ValueError:
                raise ProviderFailure("invalid cache") from None
        raise ProviderFailure("unavailable")


@dataclass(frozen=True)
class Providers:
    movie: Endpoint[Lookup, Movie]
    library: Endpoint[Lookup, LibraryState]
    availability: Endpoint[Window, Availability]
    event: Endpoint[Lookup, Event]
    episode: Endpoint[Lookup, Episode]
    book: Endpoint[Lookup, Book]
    album: Endpoint[Lookup, Album]
    transcription: Endpoint[Audio, Transcript]
    delivery: Endpoint[Notice, Delivery]
