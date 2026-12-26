# Profile and conversation verification

2026-12-26 · [Issue #17](https://github.com/achyu-dev/AfterHours/issues/17)
and [issue #18](https://github.com/achyu-dev/AfterHours/issues/18)

The owner requested one [pull request](https://github.com/achyu-dev/AfterHours/pulls?q=is%3Apr+head%3Afeat%2F17-18-preferences-and-assistant)
from `9680f4d` on `dev`. Codex used
the implementation and quality skills, Git, the GitHub CLI,
web research, editing, pytest and Chromium. Model family GPT-6, exact
variant unknown. Both prerequisite issues were closed.

## Decisions and sources

1. The [profile reader](../../backend/profile.py) keeps recognized values
   separate from raw notes. The explicit reload validates a candidate
   before replacing the in-memory snapshot. Local dates use
   [IANA zone data](https://docs.python.org/3.14/library/zoneinfo.html).
   The [public profile](../../USER.example.md) contains fictional data.
2. The [intent schema](../../backend/intents.py) uses
   [discriminated unions](https://docs.pydantic.dev/latest/concepts/unions/#discriminated-unions)
   with [strict validation](https://docs.pydantic.dev/latest/concepts/strict_mode/).
   The [assistant](../../backend/assistant.py) retains bounded IDs and
   dates in one revisioned row. [SQLite foreign keys](https://www.sqlite.org/foreignkeys.html)
   remove it when the parent session is cleaned up.
3. Date changes stay drafts. The demo timer follows the existing
   [approval boundary](../../backend/approvals.py) and
   [transaction authorization guidance](https://cheatsheetseries.owasp.org/cheatsheets/Transaction_Authorization_Cheat_Sheet.html).
   It checks the exact proposal and current grant before the effect.

## Test and review

1. [Parser tests](../../tests/unit/test_profile.py) cover partial and
   unfamiliar sections, midnight, invalid zones, linked files and attempts
   to grant permissions. [API tests](../../tests/integration/test_conversation.py)
   exercise stale IDs, session isolation, malformed requests, corrected
   and revoked approvals, expiry and reopening with a controlled clock.
2. [Browser tests](../../tests/functional/connection.spec.ts) edit a disposable
   fictional profile and verify both successful and failed reloads without
   changes to file contents. They also cover an ambiguous request, an
   ordinal, corrected dates, cancellation and timer confirmation without
   a model. A broad message selector originally matched two controls.
   The test now selects the textbox by role.
3. Desktop and phone review identified a partly hidden reload button and
   inactive options after an ambiguous date. The settings list now scrolls
   separately and the assistant offers the current choices again.
   A second Chromium check at 360 by 740 confirmed that the button was
   in view and a repeated choice opened the correct date draft.
4. The full pre-commit run passed, including lockfile checks, formatting,
   lint, types and 97 tests (27 unit, 7 functional and 63 integration).
   The production build passed. All 71 local links and anchors in the
   changed documentation resolved.

## Limits

All profile checks used fictional files. No owner profile, live provider,
model, voice service or calendar was accessed. Countdown state belongs to
the current session. Durable notifications and calendar changes remain
outside this scope. [Hosted checks](https://github.com/achyu-dev/AfterHours/actions?query=branch%3Afeat%2F17-18-preferences-and-assistant)
run separately on GitHub.
See the [manual steps](../../README.md#try-the-offline-assistant).
