"""Join cast credits to film details and independently supplied library observations."""

import re
import unicodedata
from dataclasses import dataclass

from backend.approvals import Message
from backend.clock import Clock
from backend.profile import Preferences
from backend.providers import LibraryState, Movie, Source


@dataclass(frozen=True)
class Credit:
    actor: str
    role: str
    aliases: tuple[str, ...]
    source: str | None = None


@dataclass(frozen=True)
class Film:
    details: Movie
    year: int
    cast: tuple[str, ...]
    clues: tuple[str, ...]
    language: str
    order: int = 1


class LibraryReading(LibraryState):
    runtime: int | None = None
    link: str | None = None
    status: str


class Match(Message):
    item_id: str
    title: str
    year: int
    minutes: int
    reason: str
    source: str
    url: str | None
    credit_url: str | None
    available: bool | None
    watched: bool | None
    library_url: str | None = None
    library_status: str | None = None
    library_at: int | None = None
    catalog_at: int | None = None
    language: str | None = None


def words(text: str) -> str:
    plain = "".join(
        c for c in unicodedata.normalize("NFKD", text.casefold()) if not unicodedata.combining(c)
    )
    return " " + " ".join(re.findall(r"[^\W_]+", plain)) + " "


TOPICS = {
    "detective": (
        "detective",
        "detectives",
        "mystery",
        "sleuth",
        "whodunit",
        "investigator",
        "sherlock",
        "policière",
        "policier",
        "policíaca",
        "misterio",
        "enquête",
        "जासूसी",
    ),
    "comedy": ("comedy", "funny", "comedia"),
    "romance": ("romance", "romantic"),
    "horror": ("horror", "scary"),
}
LANGUAGES = {
    "English": ("english", "inglés"),
    "Spanish": ("spanish", "español"),
    "French": ("french", "français"),
    "Hindi": ("hindi",),
}


def contains(query: str, aliases: tuple[str, ...]) -> bool:
    return any(words(alias) in query for alias in aliases)


@dataclass(frozen=True)
class Catalog:
    credits: tuple[Credit, ...]
    films: tuple[Film, ...]
    library: dict[str, LibraryState]
    attribution: str = "Offline cast credits and demo library"
    problem: str = ""

    def recognizes(self, text: str) -> bool:
        query = words(text)
        return contains(
            query, ("film", "movie", "película", "cinéma", "detective", "whodunit", "sleuth")
        ) or any(contains(query, (c.actor, c.role, *c.aliases)) for c in self.credits)

    def find(
        self, text: str, prefs: Preferences, excluded: set[str]
    ) -> tuple[tuple[Match, ...], str]:
        if self.problem:
            return (), self.problem
        query = words(text)
        credits = [c for c in self.credits if contains(query, (c.actor, c.role, *c.aliases))]
        names = sorted({c.actor for c in credits})
        if len(names) > 1:
            explicit = [name for name in names if words(name) in query]
            if len(explicit) != 1:
                return (
                    (),
                    f"Which actor did you mean, {' or '.join(names)}? Name the actor.",
                )
            credits = [c for c in credits if c.actor == explicit[0]]
        if not credits:
            return (), "I need another clue. Which actor or role do you remember?"
        credit = credits[0]
        topics = {key for key, aliases in TOPICS.items() if contains(query, aliases)}
        languages = {key for key, aliases in LANGUAGES.items() if contains(query, aliases)}
        sequel = contains(query, ("sequel", "second film", "second movie", "secuela"))
        matches = []
        for film in self.films:
            item = film.details.source.item_id
            if (
                credit.actor not in film.cast
                or item in excluded
                or not topics.issubset(film.clues)
                or (languages and film.language not in languages)
                or (sequel and film.order == 1)
            ):
                continue
            state = self.library.get(item)
            if state and state.source.item_id != item:
                state = None
            reading = state if isinstance(state, LibraryReading) else None
            available = state.available if state else None
            watched = state.watched if state else None
            rank = (
                prefs.prefer_unwatched and watched is not False,
                prefs.prefer_local and available is not True,
                prefs.prefer_unwatched and watched is True,
                film.order,
                film.year,
                item,
            )
            details = film.details
            remote = details.source.provider == "tmdb"
            reason = (
                f"{credit.actor} played {credit.role} and appears in {details.title} ({film.year})."
            )
            if not remote:
                reason += (
                    f" The {film.language} film features a {film.clues[0]} story. "
                    f"Viewing order · {film.order}."
                )
            if available and watched is False and (prefs.prefer_local or prefs.prefer_unwatched):
                reason += (
                    " Jellyfin marked it unwatched at lookup."
                    if reading
                    else " It is local and unwatched in the demo library."
                )
            matches.append(
                (
                    rank,
                    Match(
                        item_id=item,
                        title=details.title,
                        year=film.year,
                        minutes=reading.runtime
                        if reading and reading.runtime
                        else details.runtime_minutes,
                        library_url=reading.link if reading else None,
                        library_status=reading.status if reading else None,
                        library_at=int(reading.source.observed_at.timestamp()) if reading else None,
                        catalog_at=int(details.source.observed_at.timestamp()) if remote else None,
                        language=film.language if remote else None,
                        reason=reason,
                        source=details.source.attribution,
                        url=str(details.source.url) if details.source.url else None,
                        credit_url=credit.source,
                        available=available,
                        watched=watched,
                    ),
                )
            )
        matches.sort(key=lambda pair: pair[0])
        if not matches:
            return (
                (),
                f"No matching credit in {self.attribution}. Try another actor, role or language.",
            )
        return tuple(
            m for _, m in matches[:3]
        ), f"{credit.role} → {credit.actor.rstrip('.')}. Choose a film to check your evening."


def fixture_catalog(clock: Clock) -> Catalog:
    def source(item: str, attribution: str, url: str | None = None) -> Source:
        return Source.model_validate(
            dict(
                provider="fixture",
                item_id=item,
                attribution=attribution,
                url=url,
                observed_at=clock.now(),
            )
        )

    actor = "Robert Downey Jr."
    other = "Mira Sol"
    credits = (
        Credit(
            actor,
            "Iron Man",
            ("tony stark", "robert downey", "ironman", "rdj", "hombre de hierro", "l'homme de fer"),
            "https://catalog.afi.com/Film/55497-IRON-MAN",
        ),
        Credit(other, "Captain Lumen", ("capitana lumen", "the masked pilot")),
        Credit("Alex Vale", "Nightwing Pilot", ("the masked pilot",)),
    )
    films = (
        Film(
            Movie(
                title="Sherlock Holmes",
                runtime_minutes=128,
                source=source(
                    "holmes",
                    "BFI",
                    "https://www.bfi.org.uk/film/65cab576-03e9-5a65-bec0-3852b721a963/sherlock-holmes",
                ),
            ),
            2009,
            (actor,),
            ("detective",),
            "English",
        ),
        Film(
            Movie(
                title="Sherlock Holmes: A Game of Shadows",
                runtime_minutes=129,
                source=source(
                    "shadows",
                    "Swank",
                    "https://www.swank.com/college-campus/details/23136-sherlock-holmes-a-game-of-shadows",
                ),
            ),
            2011,
            (actor,),
            ("detective",),
            "English",
            2,
        ),
        Film(
            Movie(
                title="La última pista",
                runtime_minutes=83,
                source=source("pista", "Fictional credits"),
            ),
            2022,
            (other,),
            ("detective",),
            "Spanish",
        ),
        Film(
            Movie(
                title="The Missing Map",
                runtime_minutes=97,
                source=source("map", "Fictional credits"),
            ),
            2023,
            ("Alex Vale",),
            ("detective",),
            "English",
        ),
    )
    library = {
        item: LibraryState(source=source(item, "Demo library"), available=True, watched=seen)
        for item, seen in (("holmes", False), ("shadows", True), ("map", None))
    }
    return Catalog(credits, films, library)
