import pytest

from backend.approvals import ACTION, ACTOR, TARGET, permitted


@pytest.mark.parametrize(
    ("actor", "action", "target"),
    [
        ("worker", ACTION, TARGET),
        ("model", ACTION, TARGET),
        (ACTOR, "grant_access", TARGET),
        (ACTOR, ACTION, "other.clock"),
    ],
)
def test_grants_are_limited_to_the_registered_scope(actor: str, action: str, target: str) -> None:
    assert not permitted(actor, action, target, granted=True)


def test_registered_action_still_requires_an_explicit_grant() -> None:
    assert not permitted(ACTOR, ACTION, TARGET)
    assert permitted(ACTOR, ACTION, TARGET, granted=True)
