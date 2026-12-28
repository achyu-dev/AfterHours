"""Ranking uses independent evidence and personal preferences, never an assumed genre."""

from dataclasses import replace

import pytest

from backend.cinema import fixture_catalog
from backend.clock import SystemClock
from backend.profile import Preferences


def test_film_order_tracks_actual_runtime_and_watched_preference():
    catalog = fixture_catalog(SystemClock())
    first, second, *rest = catalog.films
    different = replace(first, details=first.details.model_copy(update={"runtime_minutes": 101}))
    library = dict(catalog.library)
    library["shadows"] = library["shadows"].model_copy(update={"watched": False})
    library["holmes"] = library["holmes"].model_copy(update={"watched": True})
    altered = replace(catalog, films=(second, different, *rest), library=library)
    clue = "Mystery movie with Tony Stark's actor"
    matches, _ = altered.find(clue, Preferences(), set())
    assert [m.minutes for m in matches] == [129, 101]
    ordered, _ = altered.find(clue, Preferences(prefer_unwatched=False), set())
    assert [m.minutes for m in ordered] == [101, 129]
    sequel, _ = altered.find("Iron Man detective sequel", Preferences(), set())
    assert [m.item_id for m in sequel] == ["shadows"]


@pytest.mark.parametrize(
    ("clue", "expected"),
    [
        ("Una película de misterio en español con Capitana Lumen", "pista"),
        ("Who played the masked pilot in a mystery film?", None),
        ("Comedy with Iron Man", None),
        ("A mystery with someone unknown", None),
        ("Mira Sol in an English film", None),
        ("Le film policier avec Tony Stark", "holmes"),
        ("Alex Vale detective film", "map"),
    ],
)
def test_credit_evidence_and_ambiguity(clue, expected):
    matches, explanation = fixture_catalog(SystemClock()).find(clue, Preferences(), set())
    if expected is None:
        assert not matches and explanation
    else:
        assert matches[0].item_id == expected


def test_missing_library_observation_is_unknown_and_local_preference_is_optional():
    catalog = fixture_catalog(SystemClock())
    partial = replace(catalog, library={"shadows": catalog.library["shadows"]})
    matches, _ = partial.find("Detective with Iron Man", Preferences(prefer_unwatched=False), set())
    assert (
        matches[0].item_id == "shadows"
        and matches[1].available is None
        and matches[1].watched is None
    )
    ordered, _ = partial.find(
        "Detective with Iron Man", Preferences(prefer_unwatched=False, prefer_local=False), set()
    )
    assert ordered[0].item_id == "holmes"
