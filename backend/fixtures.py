"""Explicit offline registration. No plugin discovery or outbound transport."""

from datetime import timedelta

from backend.clock import Clock, utc
from backend.providers import (
    Album,
    Audio,
    Availability,
    Book,
    Contract,
    Delivery,
    Endpoint,
    Episode,
    Event,
    LibraryState,
    Lookup,
    Movie,
    Notice,
    Providers,
    Result,
    Transcript,
    Window,
)


def fixtures(clock: Clock) -> Providers:
    observed = utc(clock.now())
    slot = Window(start=observed + timedelta(hours=1), end=observed + timedelta(hours=2))

    def fixture[Q: Contract, R: Result](
        request: type[Q], result: type[R], item: str, **data: object
    ) -> Endpoint[Q, R]:
        async def read(query: Q) -> object:
            if isinstance(query, Lookup) and query.item_id != item:
                raise LookupError
            fields = data
            if isinstance(query, Window):
                overlap = utc(query.start) < slot.end and utc(query.end) > slot.start
                fields = {"busy": (slot,) if overlap else ()}
            return {
                "source": {
                    "provider": "fixture",
                    "item_id": item,
                    "attribution": "AfterHours fictional examples",
                    "observed_at": observed,
                    "url": f"https://example.org/{item}" if request is Lookup else None,
                },
                **fields,
            }

        return Endpoint("fixture", request, result, read, clock)

    return Providers(
        movie=fixture(Lookup, Movie, "film-1", title="A Lantern at Dusk", runtime_minutes=94),
        library=fixture(Lookup, LibraryState, "film-1", available=True, watched=False),
        availability=fixture(Window, Availability, "calendar-1"),
        event=fixture(Lookup, Event, "event-1", title="Sketching the lake", when=slot),
        episode=fixture(
            Lookup, Episode, "episode-1", series="Upstream", number=2, released_at=observed
        ),
        book=fixture(Lookup, Book, "book-1", title="Late Ferries", author="Remi Shore"),
        album=fixture(Lookup, Album, "album-1", title="Lakeside", artist="Evening Office"),
        transcription=fixture(Audio, Transcript, "voice-1", text="A quiet evening", seconds=2.0),
        delivery=fixture(Notice, Delivery, "notice-1", status="disabled"),
    )
