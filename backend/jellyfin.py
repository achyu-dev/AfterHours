"""Resolve only the configured viewer's accessible movies. Never retain the inventory."""

import re
from dataclasses import dataclass, replace

from backend.cinema import Catalog, Film, LibraryReading, words
from backend.clock import Clock
from backend.movie_http import Payload, Reader, label, number, rows
from backend.providers import LibraryState, ProviderFailure, Source


def identifier(value: object) -> str:
    raw = label(value)
    if re.fullmatch(r"[a-fA-F0-9]{32}|[a-fA-F0-9]{8}(-[a-fA-F0-9]{4}){3}-[a-fA-F0-9]{12}", raw):
        return raw.replace("-", "").lower()
    return ""


def match(film: Film, items: list[Payload]) -> tuple[Payload | None, str]:
    primary, fallback = [], []
    for item in items:
        if item.get("Type") != "Movie":
            continue
        ids = item.get("ProviderIds")
        if ids is not None and not isinstance(ids, dict):
            continue
        key = next((v for k, v in (ids or {}).items() if k.lower() == "tmdb"), None)
        if key is not None:
            if label(key) == film.details.source.item_id.removeprefix("tmdb-"):
                primary.append(item)
        elif (
            words(label(item.get("Name"))) == words(film.details.title)
            and number(item.get("ProductionYear")) == film.year
        ):
            fallback.append(item)
    hits = primary or fallback
    if len(hits) > 1:
        return None, "Multiple editions. Choose an edition in Jellyfin."
    if not hits:
        return None, "Missing from this library"
    hit = hits[0]
    if hit.get("ProductionYear") not in (None, film.year):
        return None, "Conflicting release year"
    if hit.get("LocationType") in ("Virtual", "Offline") or hit.get("IsPlaceHolder") is True:
        return None, "Item unavailable"
    return hit, "In Jellyfin"


@dataclass(frozen=True)
class Jellyfin:
    reader: Reader
    viewer: str
    clock: Clock

    def _inventory(self, deadline: float) -> list[Payload]:
        viewer = identifier(self.viewer)
        if not viewer:
            raise ProviderFailure("invalid viewer")
        me = self.reader.get("/Users/Me", deadline)
        if identifier(me.get("Id")) != viewer:
            raise ProviderFailure("authentication failed")
        items: list[Payload] = []
        for _ in range(4):
            data = self.reader.get(
                "/Items",
                deadline,
                userId=viewer,
                recursive="true",
                includeItemTypes="Movie",
                fields="ProviderIds",
                enableUserData="true",
                enableImages="false",
                collapseBoxSetItems="false",
                enableTotalRecordCount="true",
                startIndex=len(items),
                limit=100,
            )
            page = rows(data, "Items")
            count = data.get("TotalRecordCount")
            items.extend(page)
            if type(count) is not int or count < len(items) or len(page) > 100:
                raise ProviderFailure("invalid response")
            if len(items) == count:
                return items
            if not page:
                break
        # A partial scan cannot exclude another edition or justify a missing result.
        raise ProviderFailure("incomplete library")

    def _reading(self, film: Film, items: list[Payload], problem: str) -> LibraryReading:
        item, status = (None, problem) if problem else match(film, items)
        source = Source(
            provider="jellyfin",
            item_id=film.details.source.item_id,
            attribution="Jellyfin",
            observed_at=self.clock.now(),
        )
        if item:
            item_id, server = identifier(item.get("Id")), identifier(item.get("ServerId"))
            if item_id and server:
                user = item.get("UserData")
                played = user.get("Played") if isinstance(user, dict) else None
                ticks = number(item.get("RunTimeTicks"))
                minutes = (ticks + 599_999_999) // 600_000_000
                return LibraryReading(
                    source=source,
                    available=True,
                    watched=played if isinstance(played, bool) else None,
                    runtime=minutes if 0 < minutes <= 1440 else None,
                    link=f"{self.reader.origin}/web/#/details?id={item_id}&serverId={server}",
                    status=status,
                )
            status = "Invalid item link"
        return LibraryReading(
            source=source,
            available=False if status == "Missing from this library" else None,
            watched=None,
            status=status,
        )

    def enrich(self, catalog: Catalog, deadline: float) -> Catalog:
        problem = ""
        try:
            items = self._inventory(deadline)
        except ProviderFailure as exc:
            items = []
            problem = f"Jellyfin {exc}"
        library: dict[str, LibraryState] = {
            film.details.source.item_id: self._reading(film, items, problem)
            for film in catalog.films
        }
        return replace(catalog, library=library, attribution="TMDB and Jellyfin")
