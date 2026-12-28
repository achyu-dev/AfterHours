# Movie night and local history

2026-12-27 · [#20](https://github.com/achyu-dev/AfterHours/issues/20),
[#21](https://github.com/achyu-dev/AfterHours/issues/21),
[#22](https://github.com/achyu-dev/AfterHours/issues/22),
[#23](https://github.com/achyu-dev/AfterHours/issues/23) and
[#24](https://github.com/achyu-dev/AfterHours/issues/24).

The owner requested a single local branch from `dev`. Codex verified
[PR #72](https://github.com/achyu-dev/AfterHours/pull/72) merged at
`b97d2ed`. It delivered the history controls while #20 stayed open.
The other prerequisites outside this group were closed. Codex used
the implementation and quality skills, Git, read-only GitHub queries,
public web research, code edits, pytest and Chromium. Model family GPT-6,
exact variant unknown.

## Decisions and checks

1. [History](../../backend/history.py) now shows redacted plan and
   dismissal outcomes. [SQLite transactions](https://www.sqlite.org/lang_transaction.html)
   and [savepoints](https://www.sqlite.org/lang_savepoint.html) protect
   both the decision and the local update. Clearing completed actions
   preserves active plans. Dismissal suppression survives deletion of the
   history entry. [Integration tests](../../tests/integration/test_agenda.py)
   cover competing confirmations, two sessions racing for
   a slot, permission revocation, expiry, storage
   rollback, a calendar outage, new conflicts, restart and scoped clears.
2. The [catalog](../../backend/cinema.py) uses offline data shaped by
   [movie search](https://developer.themoviedb.org/docs/search-and-query-for-details),
   [cast credits](https://developer.themoviedb.org/reference/movie-credits)
   and [person filmography](https://developer.themoviedb.org/reference/person-movie-credits).
   Checked [Iron Man credits](https://catalog.afi.com/Film/55497-IRON-MAN),
   [the original film](https://www.bfi.org.uk/film/65cab576-03e9-5a65-bec0-3852b721a963/sherlock-holmes)
   and [the sequel](https://www.swank.com/college-campus/details/23136-sherlock-holmes-a-game-of-shadows).
   [Ranking tests](../../tests/unit/test_cinema.py) vary the runtime, actor,
   language, ambiguity, viewing preference and private library evidence.
3. [ZoneInfo](https://docs.python.org/3.14/library/zoneinfo.html) supplies
   local boundaries. The [free/busy contract](https://developers.google.com/workspace/calendar/api/v3/reference/freebusy/query)
   uses exclusive ends. [Planner tests](../../tests/unit/test_planner.py)
   cover elapsed time across both DST transitions, exact fits, all-day
   blocks, adjacent gaps, overlap, overnight windows, timezone changes
   and a duplicated mirror.
4. [Playwright configuration](https://playwright.dev/docs/test-configuration)
   starts the frontend. The [replay](../../tests/functional/movie.spec.ts)
   starts the backend with a temporary store and fixed clock. It checks
   the indirect question through approval and restart, then a booked
   evening with a different runtime and no hold. The
   [manual walkthrough](../../README.md#replay-movie-night) also produced
   one confirmed 21:30–23:38 plan.

## Review and limits

1. A test caught inconsistent revision field names. Plan controls now
   send `plan_revision` separately from the conversation revision.
   Review at 1080 by 800 and 360 by 740 showed a clipped second result
   and repeated preview text. Side-by-side desktop cards, a compact
   approval and a non-wrapping year fixed those issues in Chromium.
2. The first combined run exposed two browser workers competing for
   port 8000. [Playwright now uses one worker](https://playwright.dev/docs/test-parallel#disable-parallelism)
   and the [test fixture](../../tests/support/local-api.ts) checks the
   port before launching its own API. All nine Chromium cases passed
   together after the fix.
3. Full verification passed after the port fix. The all-files pre-commit
   run checked both lockfiles, formatting, lint, types, discovery and 149
   tests (50 unit, 10 functional and 89 integration). The production build
   passed. All 99 local links and anchors in changed documentation resolved.
4. Cast and runtime examples are public. All profile, library and calendar
   inputs were synthetic. No live integrations, owner files, model
   weights or external calendar writes were used.

## Handoff · 2026-12-28

The owner confirmed the walkthrough and requested one
[pull request](https://github.com/achyu-dev/AfterHours/pulls?q=is%3Apr+head%3Afeat%2F20-24-movie-agenda)
into `dev`. The [GitHub checks](https://github.com/achyu-dev/AfterHours/actions?query=branch%3Afeat%2F20-24-movie-agenda)
run separately from local verification.
