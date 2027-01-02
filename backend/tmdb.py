"""Cross-check public cast IDs and movie credits before ranking a small candidate set."""

import time
from dataclasses import dataclass, field, replace
from datetime import date

from backend.cinema import TOPICS, Catalog, Credit, Film, contains, words
from backend.clock import Clock
from backend.jellyfin import Jellyfin
from backend.movie_http import Payload, Reader, label, number, rows
from backend.providers import Movie, ProviderFailure, Source


# Only these public search titles leave the device. No interpolated chat fragments.
@dataclass(frozen=True)
class Anchor:
    title: str
    year: int
    role: str
    aliases: tuple[str, ...]


ANCHORS = (
    Anchor(
        "Iron Man",
        2008,
        "Iron Man",
        ("Tony Stark", "ironman", "hombre de hierro", "l'homme de fer", "rdj", "Robert Downey Jr"),
    ),
    Anchor("Black Widow", 2021, "Black Widow", ("Natasha Romanoff",)),
    Anchor("Harry Potter and the Philosopher's Stone", 2001, "Harry Potter", ()),
)
LANG = {"en": "English", "es": "Spanish", "fr": "French", "hi": "Hindi"}
GENRES = {9648: "detective", 35: "comedy", 10749: "romance", 27: "horror"}


def year(row: Payload) -> int:
    try:
        return date.fromisoformat(label(row.get("release_date"))).year
    except ValueError:
        return 0


def topics(row: Payload) -> tuple[str, ...]:
    text = words(" ".join(label(row.get(key)) for key in ("title", "original_title", "overview")))
    genres = row.get("genre_ids", [])
    found = (
        {GENRES[number(g)] for g in genres if number(g) in GENRES}
        if isinstance(genres, list)
        else set()
    )
    return tuple(k for k, aliases in TOPICS.items() if k in found or contains(text, aliases))


@dataclass
class MovieSources:
    tmdb: Reader
    clock: Clock
    library: Jellyfin | None = None
    language: str = "en-US"
    anchors: tuple[Anchor, ...] = ANCHORS
    _cache: dict[tuple[Anchor, str, tuple[str, ...]], tuple[float, Catalog]] = field(
        default_factory=dict, init=False
    )

    def recognizes(self, text: str) -> bool:
        return bool(self._anchors(text))

    def _anchors(self, text: str) -> list[Anchor]:
        query = words(text)
        return [a for a in self.anchors if contains(query, (a.role, *a.aliases))]

    def resolve(self, text: str) -> Catalog:
        anchors = self._anchors(text)
        if len(anchors) != 1:
            return Catalog(
                (), (), {}, "TMDB", "Which single role do you mean? Try Iron Man or Black Widow."
            )
        query = words(text)
        requested = tuple(k for k, v in TOPICS.items() if contains(query, v))
        anchor = anchors[0]
        key = (anchor, self.language, requested)
        now = time.monotonic()
        deadline = now + 10
        cached = self._cache.get(key)
        try:
            if cached and now - cached[0] < 600:
                catalog = cached[1]
            else:
                catalog = self._catalog(anchor, requested, deadline)
                self._cache[key] = (now, catalog)
        except ProviderFailure as exc:
            return Catalog(
                (), (), {}, "TMDB", f"TMDB {exc}. Try another clue or check the connection."
            )
        # A public cache hit must never reuse a viewer's watched state.
        return self.library.enrich(catalog, deadline) if self.library else catalog

    def _actor(self, anchor: Anchor, deadline: float) -> tuple[Credit, int]:
        hits: set[int] = set()
        for page in (1, 2):
            data = self.tmdb.get(
                "/search/movie",
                deadline,
                query=anchor.title,
                language=self.language,
                primary_release_year=anchor.year,
                page=page,
            )
            hits |= {
                number(row.get("id"))
                for row in rows(data, "results")
                if year(row) == anchor.year
                and words(anchor.title)
                in (words(label(row.get("original_title"))), words(label(row.get("title"))))
            }
            hits.discard(0)
            if len(hits) > 1:
                raise ProviderFailure("found more than one matching film")
            if number(data.get("total_pages")) <= page:
                break
        if not hits:
            raise ProviderFailure("found no matching film")
        movie_id = hits.pop()
        credits = self.tmdb.get(f"/movie/{movie_id}/credits", deadline, language="en-US")
        if number(credits.get("id")) != movie_id:
            raise ProviderFailure("returned inconsistent credits")
        actors = {
            number(c.get("id")): label(c.get("name"))
            for c in rows(credits, "cast")
            if any(
                words(role) == words(part)
                for role in (anchor.role, *anchor.aliases)
                for part in label(c.get("character")).split("/")
            )
            and number(c.get("id"))
            and label(c.get("name"))
        }
        if len(actors) != 1:
            raise ProviderFailure("could not identify a unique actor")
        actor_id, name = actors.popitem()
        return Credit(
            name, anchor.role, anchor.aliases, f"https://www.themoviedb.org/movie/{movie_id}/cast"
        ), actor_id

    def _catalog(self, anchor: Anchor, requested: tuple[str, ...], deadline: float) -> Catalog:
        credit, actor_id = self._actor(anchor, deadline)
        data = self.tmdb.get(f"/person/{actor_id}/movie_credits", deadline, language=self.language)
        if number(data.get("id")) != actor_id:
            raise ProviderFailure("returned inconsistent filmography")
        candidates = {}
        for row in rows(data, "cast"):
            key = number(row.get("id"))
            clues = topics(row)
            if key and set(requested).issubset(clues):
                candidates[key] = (row, clues)
        films = []
        collections: dict[int, int] = {}

        # Prefer explicit title clues before spending the detail budget on genre-only hits.
        def priority(key: int) -> int:
            row = candidates[key][0]
            return -len(
                topics({"title": row.get("title"), "original_title": row.get("original_title")})
            )

        for key in sorted(candidates, key=priority)[:6]:
            row, clues = candidates[key]
            detail = self.tmdb.get(f"/movie/{key}", deadline, language=self.language)
            title = label(detail.get("title")) or label(detail.get("original_title"))
            minutes = number(detail.get("runtime"))
            release = year(detail)
            if (
                number(detail.get("id")) != key
                or not title
                or not release
                or not 0 < minutes <= 1440
                or year(row) not in (0, release)
            ):
                continue
            lang = label(detail.get("original_language")).lower()
            if len(lang) != 2 or not lang.isascii() or not lang.isalpha():
                lang = ""
            collection = detail.get("belongs_to_collection")
            if isinstance(collection, dict) and (group := number(collection.get("id"))):
                collections[len(films)] = group
            source = Source.model_validate(
                dict(
                    provider="tmdb",
                    item_id=f"tmdb-{key}",
                    attribution="TMDB",
                    url=f"https://www.themoviedb.org/movie/{key}",
                    observed_at=self.clock.now(),
                )
            )
            film = Movie(source=source, title=title, runtime_minutes=minutes)
            films.append(
                Film(film, release, (credit.actor,), clues, LANG.get(lang, lang or "Unknown"))
            )
        if not films:
            raise ProviderFailure("found no verifiable movie with a runtime")
        for i, group in collections.items():
            earlier = {
                films[j].year
                for j, g in collections.items()
                if group == g and films[j].year < films[i].year
            }
            films[i] = replace(films[i], order=1 + len(earlier))
        return Catalog((credit,), tuple(films), {}, "TMDB")
