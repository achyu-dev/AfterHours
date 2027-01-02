"""Synthetic v3 and Jellyfin 12 contracts through the production normalizers."""

import time
from urllib.parse import parse_qs, urlsplit

import pytest

from backend.clock import SystemClock
from backend.demo import create_demo
from backend.movie_http import Reader
from backend.profile import Preferences
from backend.storage import Database
from tests.support.chat import connect, turn
from tests.support.movie_replay import ALTERNATE, CLUE, ITEM, SERVER, VIEWER, Replay


def search(replay: Replay):
    results, _ = replay.sources().resolve(CLUE).find(CLUE, Preferences(), set())
    return results[0]


def test_public_query_only_and_fresh_private_observations(tmp_path):
    replay = Replay()
    sources = replay.sources()
    app = create_demo(Database(tmp_path, "demo"), SystemClock(), sources=sources)
    with connect(app) as client:
        client.post("/local/workspace", json={})
        # A stale session must fail before any outside request.
        assert turn(client, 5, "text", text=CLUE).status_code == 409
        assert not replay.calls
        response = turn(client, 0, "text", text=CLUE + " PrivatePlaceholder")
        assert response.status_code == 200
        result = response.json()["reply"]
        assert "Robert Downey Jr" in result["message"]
        assert len(result["items"]) == 1
        movie = result["items"][0]["movie"]
        assert movie["url"] == "https://www.themoviedb.org/movie/10528"
        assert movie["credit_url"] == "https://www.themoviedb.org/movie/1726/cast"
        assert (
            movie["library_url"]
            == f"https://library.example.invalid/web/#/details?id={ITEM}&serverId={SERVER}"
        )
        assert movie["watched"] is False and movie["minutes"] == 129
        assert movie["catalog_at"] <= movie["library_at"] <= time.time()
        assert "viewer-example" not in response.text and VIEWER not in response.text
        replay.items[0]["UserData"] = {"Played": True}
        again = turn(client, 1, "text", text=CLUE).json()["reply"]["items"][0]["movie"]
        assert again["watched"] is True
        assert again["catalog_at"] == movie["catalog_at"]
    public = [c for c in replay.calls if urlsplit(c).hostname == "api.themoviedb.org"]
    assert len(public) == 4 and parse_qs(urlsplit(public[0]).query)["query"] == ["Iron Man"]
    assert all(
        "PrivatePlaceholder" not in url and "example" not in url and VIEWER not in url
        for url in public
    )
    query = parse_qs(urlsplit(replay.calls[-1]).query)
    assert query["userId"] == [VIEWER] and query["enableUserData"] == ["true"]
    assert query["recursive"] == ["true"] and query["includeItemTypes"] == ["Movie"]
    assert query["fields"] == ["ProviderIds"] and "viewer-example" not in replay.calls[-1]


def test_localized_title_on_second_page_and_no_library():
    replay = Replay()
    replay.catalog["Captain Lumen1"] = {"results": [], "total_pages": 2}
    sources = replay.sources()
    sources.library = None
    sources.language = "es-ES"
    films, text = sources.resolve(ALTERNATE).find(ALTERNATE, Preferences(), set())
    assert "Mira Sol" in text and len(films) == 1
    film = films[0]
    assert (film.title, film.language, film.year, film.minutes) == (
        "La última pista",
        "Spanish",
        2022,
        83,
    )
    assert film.available is film.watched is film.library_url is None
    assert "language=es-ES" in replay.calls[1] and "page=2" in replay.calls[1]


@pytest.mark.parametrize(
    ("status", "reason"),
    [
        (401, "authentication failed"),
        (429, "rate limited"),
        (0, "timed out"),
        (503, "unavailable"),
        (302, "unavailable"),
    ],
)
def test_public_failures_stop_before_library(status, reason):
    replay = Replay()
    replay.fail["/search/movie"] = status
    sources = replay.sources()
    results, text = sources.resolve(CLUE).find(CLUE, Preferences(), set())
    assert not results and reason in text and "private" not in text
    if status == 429:
        replay.fail.clear()
        assert "rate limited" in sources.resolve(CLUE).problem
    assert len(replay.calls) == 1


@pytest.mark.parametrize("runtime", [None, True, -1, 0, "128", 1441])
def test_missing_or_malformed_runtime_never_enters_planning(runtime):
    replay = Replay()
    replay.catalog["/movie/10528"]["runtime"] = runtime
    assert "runtime" in replay.sources().resolve(CLUE).problem


def test_no_invented_cast_for_ambiguous_or_missing_results():
    replay = Replay()
    sources = replay.sources()
    replay.catalog["/movie/1726/credits"]["cast"] = [
        {"id": 1, "name": "Same Name", "character": "Iron Man"},
        {"id": 2, "name": "Same Name", "character": "Tony Stark"},
    ]
    assert "unique actor" in sources.resolve(CLUE).problem
    replay.catalog["Iron Man"] = {"results": []}
    assert "no matching film" in sources.resolve(CLUE).problem
    assert not sources.resolve("unknown film history").films
    assert len(replay.calls) == 3


def test_title_and_year_only_when_no_provider_id_and_primary_wins_across_pages():
    replay = Replay()
    local = replay.items[0]
    fallback = dict(local, Name="Sherlock Holmes", ProviderIds={}, UserData=None, Id="d" * 32)
    replay.items = [fallback]
    match = search(replay)
    assert match.available and match.watched is None
    replay.items = [dict(fallback, ProductionYear=2011), dict(fallback, ProviderIds={"Tmdb": "42"})]
    assert search(replay).available is False
    replay.items = [fallback] + [dict(fallback, Name="Other") for _ in range(99)] + [local]
    assert search(replay).watched is False
    assert "startIndex=100" in replay.calls[-1]


@pytest.mark.parametrize(
    ("update", "reason"),
    [
        ({"ProductionYear": 2011}, "Conflicting release year"),
        ({"LocationType": "Offline"}, "unavailable"),
        ({"Id": "unsafe?token=abc"}, "Invalid item link"),
        ({"ServerId": "abc#redirect"}, "Invalid item link"),
    ],
)
def test_invalid_or_unavailable_editions_do_not_offer_links(update, reason):
    replay = Replay()
    replay.items[0].update(update)
    film = search(replay)
    assert film.library_status and reason in film.library_status
    assert film.library_url is film.watched is film.available is None


def test_ambiguous_and_incomplete_libraries_do_not_select_an_edition():
    replay = Replay()
    replay.items.append(dict(replay.items[0], Id="d" * 32))
    assert "Multiple editions" in (search(replay).library_status or "")
    replay.items *= 201
    assert "incomplete" in (search(replay).library_status or "")


@pytest.mark.parametrize(
    ("status", "reason"), [(401, "authentication"), (503, "unavailable"), (0, "timed out")]
)
def test_library_failure_preserves_catalog_and_forgets_watch_state(status, reason):
    replay = Replay()
    replay.fail["/Items"] = status
    film = search(replay)
    assert film.minutes == 128 and film.available is film.watched is film.library_url is None
    assert film.library_status and reason in film.library_status


def test_wrong_viewer_stops_before_listing():
    replay = Replay()
    replay.viewer = "e" * 32
    film = search(replay)
    assert film.available is None and "authentication" in (film.library_status or "")
    assert replay.calls[-1].endswith("/Users/Me")


@pytest.mark.parametrize(
    "base",
    [
        "http://library.invalid",
        "https://u:p@library.invalid",
        "https://library.invalid/?key=abc",
        "https://library.invalid/#other",
    ],
)
def test_unsafe_library_origins_cannot_become_item_links(base):
    with pytest.raises(ValueError):
        Reader.jellyfin(base, "example")


def test_same_collection_uses_release_order_and_requested_sequel():
    replay = Replay()
    replay.catalog["/person/3223/movie_credits"]["cast"] = [
        {"id": 20, "genre_ids": [9648]},
        {"id": 10528, "title": "Sherlock Holmes"},
    ]
    replay.catalog["/movie/10528"]["belongs_to_collection"] = {"id": 12}
    replay.catalog["/movie/20"] = {
        "id": 20,
        "title": "A second case",
        "original_language": "en",
        "release_date": "2011-01-01",
        "runtime": 110,
        "belongs_to_collection": {"id": 12},
    }
    catalog = replay.sources().resolve(CLUE)
    prefs = Preferences(prefer_unwatched=False, prefer_local=False)
    assert [m.year for m in catalog.find(CLUE, prefs, set())[0]] == [2009, 2011]
    assert [m.year for m in catalog.find(CLUE + " sequel", prefs, set())[0]] == [2011]


def test_network_loss_and_bad_response_do_not_expose_remote_details():
    def disconnected(url, authorization, timeout):
        raise OSError("synthetic account detail")

    sources = Replay().sources()
    sources.tmdb.transport = disconnected
    assert (
        sources.resolve(CLUE).problem == "TMDB offline. Try another clue or check the connection."
    )
    sources.tmdb.transport = lambda *_: (200, "", b"not JSON")
    assert "invalid response" in sources.resolve(CLUE).problem
