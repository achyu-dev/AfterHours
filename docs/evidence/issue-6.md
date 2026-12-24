# Test discovery and browser recovery

2026-12-24 · [Issue #6](https://github.com/achyu-dev/AfterHours/issues/6)

## Build and review

The owner requested the next issue after merging [PR #64](https://github.com/achyu-dev/AfterHours/pull/64).
Codex verified #4 and #5 were closed, updated `dev` and started
`test/6-test-categories` at `2cabec6`. Tools included Git, GitHub CLI, web
search, package metadata, file editing and local test runners. Model family
GPT-6, exact variant unknown.

1. Reviewed the existing health contract, Git privacy tests and two browser
   journeys. The keyboard test intercepted both responses, so it could pass
   with a broken web-to-API connection. Extended that journey with a
   [Playwright fixture](../../tests/support/local-api.ts) that starts FastAPI
   after the offline state and stops its own process during teardown. The
   phone test still interrupts the browser request to exercise a separate
   failure. See [Playwright configuration](https://playwright.dev/docs/test-configuration)
   and [fixture lifetimes](https://playwright.dev/docs/test-fixtures).
2. Added [unit cases](../../tests/unit/health-route.test.ts) for an upstream
   HTTP success with malformed JSON or an unhealthy status. The real handler
   must return 503 without relaying diagnostic text. The API contract test
   checks the backend response, while the browser verifies keyboard recovery
   and focus. These checks catch different regressions.
3. Pinned Vitest 5.1.2 with Vite 8.4.6 in the npm lock. Both support the
   pinned Node.js 24.24.0. Restricted [Vitest discovery](https://vitest.dev/config/include)
   to unit and integration files and turned off [Vite environment file loading](https://vite.dev/config/shared-options#envdir).
   Kept browser specs under `tests/functional/` and configured
   [pytest discovery](https://docs.pytest.org/en/stable/example/pythoncollection.html)
   across all three directories.
4. The [test command](../../scripts/run_tests.py) checks Git-visible source
   paths before execution. Its list mode compares runner collection with
   expected files. During review, [Vitest list](https://vitest.dev/guide/cli)
   reported a parameterized test as one template. Using `--no-static-parse`
   returned both cases. Playwright uses [list mode](https://playwright.dev/docs/test-cli)
   without starting servers. Reviewers still assess assertion quality and
   duplication of outcomes under [the contributor rules](../../AGENTS.md#layout-and-checks).

## Verification

1. Ran each [documented category](../../README.md#run-the-tests), then
   `npm test`. Two unit, three functional and three integration cases passed.
   The combined run executed four pytest cases, two Vitest cases and two
   Chromium cases. Compared the full `--list` output with the three separate
   lists. All eight runner, file and case combinations matched exactly once.
2. The [discovery regression test](../../tests/integration/test_discovery.py)
   used a temporary Git repository with staged and untracked files. A
   single-category command rejected two colocated tests, a misplaced browser
   spec and a fourth category. Separate disposable checks rejected a Python
   file with no collected cases and two Vitest cases sharing a name.
3. Verified the keyboard retry with real Next.js and FastAPI servers on
   loopback. The browser observed the API outage and reconnected after
   startup. The test server shut down after the case.
4. The uv lock check, locked sync, Ruff lint and format, ty, clean npm
   install, dependency tree check, ESLint, TypeScript, Prettier and Next.js
   production build passed.

At the owner's request, Codex opened
[PR #65](https://github.com/achyu-dev/AfterHours/pull/65) into `dev` on
2026-12-24. The pre-publication rerun passed all eight tests and the
production build. Browser coverage is limited to Chromium. Hooks and hosted
checks are pending [#7](https://github.com/achyu-dev/AfterHours/issues/7)
and [#8](https://github.com/achyu-dev/AfterHours/issues/8).
