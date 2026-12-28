"""The offline grammar is intentionally small. Only complete phrases match."""

import re
from typing import Annotated, Literal

from pydantic import Field

from backend.approvals import Message, TimerPreview

type Day = Literal[
    "today",
    "tomorrow",
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
]


class Text(Message):
    kind: Literal["text"]
    text: str = Field(min_length=1, max_length=500, pattern=r"\S")


class Command(Message):
    kind: Literal["suggest", "plans", "agenda", "cancel", "stop_timer"]


class Select(Message):
    kind: Literal["select"]
    item_id: str = Field(pattern=r"^[a-z0-9-]{1,48}$")


class When(Message):
    kind: Literal["date"]
    day: Day


class Timer(Message):
    kind: Literal["timer"]
    minutes: int = Field(ge=1, le=30)


class Confirm(Message):
    kind: Literal["confirm"]
    preview: TimerPreview


class MovieAction(Message):
    kind: Literal["watch", "another", "why", "save", "dismiss"]


class PlanAction(Message):
    kind: Literal["move_plan", "cancel_plan", "explain_plan"]
    plan_id: str = Field(pattern=r"^[a-f0-9]{32}$")
    plan_revision: int = Field(ge=1)
    day: Day | None = None


class MovieDecision(Message):
    kind: Literal["confirm_movie"]
    key: str = Field(pattern=r"^[a-f0-9]{32}$")


class Saved(Message):
    kind: Literal["saved"]
    item_id: str = Field(pattern=r"^[a-z0-9-]{1,48}$")


type Intent = (
    Command | Select | When | Timer | Confirm | MovieAction | PlanAction | MovieDecision | Saved
)
type Input = Annotated[Text | Intent, Field(discriminator="kind")]


class Turn(Message):
    revision: int = Field(ge=0)
    intent: Input


class Clarify(Exception):
    """Messages here are fixed application copy, never interpolated user input."""


class Unrecognized(Clarify):
    """Only unrecognized text is eligible for optional local inference."""


def parse(text: str, results: tuple[str, ...]) -> Intent:
    phrase = " ".join(text.casefold().split()).rstrip(".?!")
    if phrase in {
        "why",
        "why this",
        "why this one",
        "why did you choose this",
        "why did you choose it",
        "explain the match",
        "why did you pick this",
    }:
        return MovieAction(kind="why")
    if phrase in {
        "watch tonight",
        "can i watch it tonight",
        "can i watch this tonight",
        "can i watch that tonight",
        "does it fit tonight",
        "can i fit it in tonight",
        "tonight",
    }:
        return MovieAction(kind="watch")
    if phrase in {"another time", "try another time"}:
        return MovieAction(kind="another")
    if phrase in {"save for later", "save it for later"}:
        return MovieAction(kind="save")
    if phrase in {"dismiss", "dismiss it"}:
        return MovieAction(kind="dismiss")
    if phrase in {
        "ideas",
        "show ideas",
        "suggest something",
        "what can i do tonight",
        "show suggestions",
    }:
        return Command(kind="suggest")
    if phrase in {"agenda", "show my agenda", "show agenda", "show my plans", "show my plan"}:
        return Command(kind="agenda")
    if phrase in {"plans", "show plans"}:
        return Command(kind="plans")
    if phrase in {"cancel", "never mind", "nevermind", "forget it"}:
        return Command(kind="cancel")
    if phrase in {"stop timer", "cancel timer", "stop the timer"}:
        return Command(kind="stop_timer")
    if match := re.fullmatch(r"(?:choose |pick )?(?:the )?(first|second|third)(?: one)?", phrase):
        position = ("first", "second", "third").index(match[1])
        if position >= len(results):
            raise Clarify("Which result? Ask for ideas or plans first.")
        return Select(kind="select", item_id=results[position])
    if match := re.fullmatch(
        r"(?:(?:actually|no|instead),? )?(?:what about |move (?:that|it) to |make it |on )?"
        r"(today|tomorrow|monday|tuesday|wednesday|thursday|friday|saturday|sunday)(?: instead)?",
        phrase,
    ):
        return When.model_validate({"kind": "date", "day": match[1]})
    if match := re.fullmatch(
        r"(?:start |set )?(?:a )?timer (?:for )?([0-9]{1,3}) (?:minutes?|mins?)", phrase
    ):
        if 1 <= int(match[1]) <= 30:
            return Timer(kind="timer", minutes=int(match[1]))
    if "timer" in phrase:
        raise Clarify("How long? Try “timer for 5 minutes” (1 to 30 whole minutes).")
    if phrase.startswith("move "):
        raise Clarify("Which day? Try “move that to Friday” after selecting one item.")
    if phrase in {"yes", "confirm", "approve"}:
        raise Clarify("Use the confirmation button on a specific preview.")
    raise Unrecognized("I can’t do that here. Try “ideas”, “plans” or “timer for 5 minutes”.")
