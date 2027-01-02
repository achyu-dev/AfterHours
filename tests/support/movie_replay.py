"""Small hand-authored responses. No connections or real account data."""

import json
from urllib.parse import parse_qs, urlsplit

from backend.clock import SystemClock
from backend.jellyfin import Jellyfin
from backend.movie_http import Payload, Reader
from backend.tmdb import ANCHORS, Anchor, MovieSources

VIEWER = "a" * 32
SERVER = "b" * 32
ITEM = "c" * 32
CLUE = "Can you tell me a detective movie starring the guy who plays Iron Man?"
ALTERNATE = "Una película de misterio con Capitana Lumen"


class Replay:
    def __init__(self) -> None:
        self.calls: list[str] = []
        self.fail: dict[str, int] = {}
        self.catalog: dict[str, Payload] = {
            "Iron Man": {
                "results": [{"id": 1726, "title": "Iron Man", "release_date": "2008-05-02"}]
            },
            "/movie/1726/credits": {
                "id": 1726,
                "cast": [
                    {"id": 2, "name": "Robert Downey", "character": "Earlier visitor"},
                    {"id": 3223, "name": "Robert Downey Jr.", "character": "Tony Stark / Iron Man"},
                ],
            },
            "/person/3223/movie_credits": {
                "id": 3223,
                "cast": [
                    {"id": 10528, "title": "Sherlock Holmes", "genre_ids": [28]},
                    {"id": 10528, "title": "Sherlock Holmes", "genre_ids": [28]},
                    {"id": 9, "title": "A sunny afternoon", "genre_ids": [35]},
                ],
            },
            "/movie/10528": {
                "id": 10528,
                "title": "Sherlock Holmes",
                "original_language": "en",
                "runtime": 128,
                "release_date": "2009-12-25",
            },
            "Captain Lumen": {
                "results": [
                    {
                        "id": 180,
                        "original_title": "Captain Lumen",
                        "title": "Capitana Lumen",
                        "release_date": "2019-02-01",
                    }
                ]
            },
            "/movie/180/credits": {
                "id": 180,
                "cast": [{"id": 25, "name": "Mira Sol", "character": "Captain Lumen"}],
            },
            "/person/25/movie_credits": {"id": 25, "cast": [{"id": 30, "genre_ids": [9648]}]},
            "/movie/30": {
                "id": 30,
                "title": "La última pista",
                "original_language": "es",
                "runtime": 83,
                "release_date": "2022-05-23",
            },
        }
        self.items: list[Payload] = [
            dict(
                Id=ITEM,
                ServerId=SERVER,
                Type="Movie",
                Name="Local edition",
                ProductionYear=2009,
                ProviderIds={"Tmdb": "10528"},
                RunTimeTicks=129 * 600_000_000,
                UserData={"Played": False},
                LocationType="FileSystem",
            )
        ]
        self.viewer = VIEWER
        self.lose_connection = False

    def transport(self, url: str, authorization: str, timeout: float) -> tuple[int, str, bytes]:
        if url.startswith("https://api.themoviedb.org/3/"):
            assert authorization == "Bearer catalog-example"
        else:
            assert url.startswith("https://library.example.invalid/")
            assert (
                authorization.startswith("MediaBrowser ")
                and 'Token="viewer-example"' in authorization
            )
        assert 0 < timeout <= 2
        self.calls.append(url)
        parts = urlsplit(url)
        path = parts.path.removeprefix("/3")
        query = parse_qs(parts.query)
        if path in self.fail:
            if self.fail[path] == 0:
                raise TimeoutError("synthetic")
            return self.fail[path], "120", b"private error discarded"
        if path == "/Users/Me":
            data = {"Id": self.viewer}
        elif path == "/Items":
            start = int(query["startIndex"][0])
            data = {"Items": self.items[start : start + 100], "TotalRecordCount": len(self.items)}
            if self.lose_connection:
                self.fail[path] = 503
        elif path == "/search/movie":
            data = self.catalog.get(
                query["query"][0] + query["page"][0], self.catalog[query["query"][0]]
            )
        else:
            data = self.catalog[path]
        return 200, "", json.dumps(data).encode()

    def sources(self) -> MovieSources:
        clock = SystemClock()
        library = Jellyfin(
            Reader.jellyfin("https://library.example.invalid", "viewer-example", self.transport),
            VIEWER,
            clock,
        )
        return MovieSources(
            Reader.tmdb("catalog-example", self.transport),
            clock,
            library,
            anchors=(*ANCHORS, Anchor("Captain Lumen", 2019, "Captain Lumen", ("Capitana Lumen",))),
        )
