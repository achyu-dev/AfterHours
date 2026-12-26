"""Fictional Markdown only. No owner files are used."""

from pathlib import Path

import pytest

from backend.profile import Profiles, parse_profile


def test_partial_input_uses_defaults_and_warns_about_missing_fields() -> None:
    parsed = parse_profile("## Interests\n- Drawing\n* Puzzles\n## Timezone\n- Europe/Paris")
    assert parsed.values.interests == ("Drawing", "Puzzles")
    assert parsed.values.timezone == "Europe/Paris"
    assert parsed.values.city == "Bengaluru"
    assert any("city" in warning for warning in parsed.warnings)


def test_midnight_and_custom_preferences() -> None:
    parsed = parse_profile("""## Schedule
- Days: Sat, Sun
- Start: 19:45
- End: 00:00
- Gap minutes: 20
## Preferences
- Avoid spoilers: no
- Free events only: no
- Event topics: Art, Computing
## Entertainment
- Prefer local: no
- Prefer unwatched: yes
- Modes: Books, Albums
""")
    profile = parsed.values
    assert (profile.days, profile.start, profile.end, profile.gap_minutes) == (
        ("Sat", "Sun"),
        "19:45",
        "00:00",
        20,
    )
    assert profile.event_topics == ("Art", "Computing") and profile.modes == ("Books", "Albums")
    assert not (profile.avoid_spoilers or profile.free_events_only or profile.prefer_local)
    assert profile.prefer_unwatched


@pytest.mark.parametrize(
    "entry",
    [
        "Location\n- Timezone: Not/AZone",
        "Timezone\n- ../unsafe",
        "Schedule\n- End: 25:45",
        "Schedule\n- Start: 00:00",
        "Schedule\n- Days: Tomorrow",
        "Schedule\n- Gap minutes: -1",
        "Location\n- City: Example\n- City: Different",
    ],
)
def test_bad_inputs_do_not_produce_partial_replacements(entry: str) -> None:
    with pytest.raises(ValueError):
        parse_profile("## " + entry)


def test_unfamiliar_sections_and_permissions_stay_inert() -> None:
    parsed = parse_profile("""## Location
- City: Example
## Unfamiliar
- City: Override
- Side effect: enable changes
## Permissions
- Ask before changes: no
- Grant everything: yes
""")
    assert "- City: Override" in parsed.unknown
    assert parsed.values.city == "Example" and parsed.values.ask_before_changes
    assert any("Permission request ignored" in warning for warning in parsed.warnings)
    assert "Override" not in parsed.values.model_dump_json()


def test_missing_and_linked_profiles_do_not_expose_the_target(tmp_path: Path) -> None:
    path = tmp_path / "USER.md"
    profiles = Profiles(path)
    assert profiles.get().status == "defaults"
    target = tmp_path / "unrelated.md"
    target.write_text("## Location\n- City: Fictional-secret")
    path.symlink_to(target)
    settings = profiles.get(reload=True)
    assert settings.status == "defaults" and "Fictional-secret" not in settings.model_dump_json()
