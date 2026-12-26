# Local storage, provider contracts and approvals

2026-12-26 · [Issue #14](https://github.com/achyu-dev/AfterHours/issues/14),
[issue #15](https://github.com/achyu-dev/AfterHours/issues/15) and
[issue #16](https://github.com/achyu-dev/AfterHours/issues/16)

The owner requested one local branch from `374a89c` on `dev` and manual
test instructions. Codex used the project implementation and quality skills,
Git, read-only GitHub queries, web research, file editing, pytest and
Chromium. Model family GPT-6, exact variant unknown.

## Implementation decisions

1. [Storage](../../backend/storage.py) uses Python's
   [SQLite connection controls](https://docs.python.org/3.14/library/sqlite3.html#transaction-control)
   and [immediate write transactions](https://www.sqlite.org/lang_transaction.html).
   The [clock](../../backend/clock.py) keeps elapsed time in UTC and uses
   [ZoneInfo](https://docs.python.org/3.14/library/zoneinfo.html) for display.
   The local verification host had SQLite 3.53.1 and system zone data.
2. [Typed provider contracts](../../backend/providers.py) and
   [fixtures](../../backend/fixtures.py) use strict validation,
   [offset-aware times](https://docs.pydantic.dev/latest/api/types/#pydantic.types.AwareDatetime)
   and [bounded asynchronous calls](https://docs.python.org/3.14/library/asyncio-task.html#timeouts).
   [HTTP retry semantics](https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2.2)
   informed the one-attempt delivery rule.
3. A demo clock format is a reversible local change with a visible result.
   The [demo API](../../backend/demo.py) and [approval policy](../../backend/approvals.py)
   apply [origin protections](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html),
   [explicit CORS](https://fastapi.tiangolo.com/tutorial/cors/) and
   [transaction authorization](https://cheatsheetseries.owasp.org/cheatsheets/Transaction_Authorization_Cheat_Sheet.html).
   The [operating guide](../local-services.md) describes the trust boundary.

## Verification and review

1. The [storage tests](../../tests/integration/test_storage.py) exercised
   repeated startup, isolated modes, an upgrade retaining a row, failed
   migration rollback, competing writes and reopening. The
   [clock tests](../../tests/unit/test_clock.py) covered midnight and a
   repeated local hour.
2. [Provider checks](../../tests/integration/test_providers.py) covered all
   nine fixture capabilities, malformed data, retry delays, stale cache
   attribution and uncertain delivery. The [API tests](../../tests/integration/test_approvals.py)
   used temporary databases and synthetic input. Concurrent approvals
   applied once. A database trigger forced a failure after the claim and
   verified rollback. Hostile text left a pending approval unchanged.
3. The [browser journey](../../tests/functional/connection.spec.ts) exercised
   cancellation, confirmation and reload. Separate desktop and phone checks
   confirmed the stale second tab was rejected at the same revision.
   Review found that the setup guide still described the health-only API.
   The demo now shows its own startup command. The browser also validates
   each returned preview and outcome before displaying success.
4. Locked installs, all pre-commit checks and the production build passed.
   The runner found 16 unit, 4 functional and 58 integration tests. All 78
   passed. All 61 local documentation links and anchors resolved.
5. With the production web server on port 3000, Chromium confirmed the
   change against a temporary store. After restarting the API on port
   8000, a fresh browser still showed 21:30. At 360 pixels wide the page
   fit the viewport and the setup guide pointed to the demo API.

## Limits

All checks used fictional data and local services. No live provider, profile,
calendar, model, delivery or background scheduler was involved. Hosted CI and
PR publication were intentionally deferred. See the [manual steps](../../README.md#try-a-local-approval).
