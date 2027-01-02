# Codex evidence log

This log tracks the eight stages of the individual Build with Codex challenge.
The [project milestones](https://github.com/achyu-dev/AfterHours/milestones)
organize the product work. A single change can provide evidence for several
stages.

## Submission status as of 2026-12-24

1. **Timing.** The project must be new, built individually and submitted within
   one month of the workshop. The workshop date and deadline are unknown.
   Confirm both before claiming eligibility. The dates below record project
   activity only.
2. **Public work.** The [repository](https://github.com/achyu-dev/AfterHours)
   is public. Its [history](https://github.com/achyu-dev/AfterHours/commits/dev/),
   [contributor instructions](../../AGENTS.md) and
   [integration tests](../../tests/integration/test_private_paths.py) are
   available. The [first backend endpoint](../../backend/main.py) checks
   service health. The local web app checks that connection. The assistant
   is still planned.
3. **Delivery.** A runnable release or live URL with setup instructions is
   outstanding. The delivery target is a local release. Verify a clean
   installation, review the license with the owner and complete the
   [submission handoff](https://github.com/achyu-dev/AfterHours/issues/59).

## Activity by stage

The work below used Codex in the GPT-6 family. The exact model variant is
unknown. Requests are summarized and omit private inputs.

### Understand · 2026-12-22

The owner asked Codex to read the challenge, design and examples before
planning. Repository inspection and diagram review identified the first
user problem. A vague movie clue should lead to a feasible plan that can
adapt when the evening changes. The first acceptance journey is recorded in
[#24](https://github.com/achyu-dev/AfterHours/issues/24). It has yet to run.

### Plan · 2026-12-22

The owner requested a researched backlog without implementation. Codex used
web search and the GitHub API to create the [issues](https://github.com/achyu-dev/AfterHours/issues)
and dependencies. A read-back on 2026-12-23 confirmed eight milestones,
59 issues created on 2026-12-22 and 104 dependency links. There was no
code commit for this stage.

1. Prove the first journey with fictional data before connecting live
   services. Separate [calendar availability](https://github.com/achyu-dev/AfterHours/issues/28)
   from [approved holds](https://github.com/achyu-dev/AfterHours/issues/29)
   using [Google's scope reference](https://developers.google.com/workspace/calendar/api/auth).
2. Give one worker responsibility for due jobs. The
   [APScheduler 3.x FAQ](https://apscheduler.readthedocs.io/en/3.x/faq.html)
   describes the risks of sharing a job store across processes. Scheduler
   selection and restart behavior still need implementation and tests.

### Build · 2026-12-23

The owner requested repository initialization and then private file boundaries.
Codex used Git and the GitHub CLI to verify the empty checkout and establish
the shared [root commit](https://github.com/achyu-dev/AfterHours/commit/83b0f7603c8544939418a85179cfcfd3ead62d54).
[PR #60](https://github.com/achyu-dev/AfterHours/pull/60) recorded the
verification for [#1](https://github.com/achyu-dev/AfterHours/issues/1).
Codex then edited the contributor guide and exclusion rules for
[#2](https://github.com/achyu-dev/AfterHours/issues/2).
[PR #61](https://github.com/achyu-dev/AfterHours/pull/61) merged as
[11ad583](https://github.com/achyu-dev/AfterHours/commit/11ad583f699dd611400683752aeed30ed04444c7).
Both issues are closed. At this point the backend and frontend directories
were placeholders.

For [#4](https://github.com/achyu-dev/AfterHours/issues/4), Codex added a
typed health response and locked the Python toolchain in
[PR #63](https://github.com/achyu-dev/AfterHours/pull/63).
The [backend verification record](issue-4.md) documents the decisions,
checks and remaining work.

For [#5](https://github.com/achyu-dev/AfterHours/issues/5), Codex added
the web app and pinned the frontend toolchain in
[PR #64](https://github.com/achyu-dev/AfterHours/pull/64). The
[web verification record](issue-5.md) covers the browser tests, real API
recovery and failure checks.

### Test · 2026-12-23

To check #2, Codex ran Python tests and used a temporary Docker build and a
synthetic Git archive. Both outputs excluded 67 private paths and retained
four public paths. The [test record](issue-2.md) gives commands, setup and
limitations. The two integration tests passed again during #3. No application
or provider test ran.

### Test · 2026-12-24

For [#6](https://github.com/achyu-dev/AfterHours/issues/6), Codex combined
pytest, Vitest and Playwright under the three test categories. The
[collection and recovery checks](issue-6.md) cover eight distinct cases,
misplaced files and keyboard recovery against a real local API.

### Review · 2026-12-23

During self-review of #2, Codex compared the staged rules with likely backup
and credential filenames. The initial patterns missed cases including
`plans.sqlite3.bak` and `tokens.txt`. The fix aligned all three rule files
and expanded the test inputs. The [rerun](issue-2.md#verification) passed.
A full [release review](https://github.com/achyu-dev/AfterHours/issues/58)
remains outstanding.

### Document · 2026-12-23

The owner requested a [starter README](https://github.com/achyu-dev/AfterHours/commit/6ad9043fda1e8d06d7071071ec9695c1f41c875a)
and then [#3](https://github.com/achyu-dev/AfterHours/issues/3). Codex opened
[PR #62](https://github.com/achyu-dev/AfterHours/pull/62) with the
[overview](../../README.md), [architecture](../architecture.md) and this log.
The guide separates working checks from the proposed demo.

Codex rechecked calendar scopes and worker guidance, reviewed
[SQLite isolation](https://www.sqlite.org/isolation.html) and used
[GitHub's diagram guidance](https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/creating-diagrams).
The diagram rendered locally with Mermaid 11.12.0. The documented command
passed both tests in the existing checkout. All 11 relative links and anchors
resolved. Git confirmed the clone URL and branch. A fresh installation remains
unverified.

### Ship · Pending

GitHub listed zero releases on 2026-12-23. Record the actual
package, version, startup and shutdown checks, model and remaining limitations
when [#58](https://github.com/achyu-dev/AfterHours/issues/58) is performed.

### Automate · 2026-12-24

For [#7](https://github.com/achyu-dev/AfterHours/issues/7), Codex installed
local commit checks and tested failures in disposable Git repositories.
The [hook verification record](issue-7.md) covers docs-only commits,
lock drift, file checks and Markdown metadata.

For [#8](https://github.com/achyu-dev/AfterHours/issues/8) and
[#9](https://github.com/achyu-dev/AfterHours/issues/9), Codex added
read-only validation, branch push checks and per-commit PR checks. The
[CI verification record](issues-8-9.md) distinguishes synthetic event
tests from checks on GitHub.

For [#10](https://github.com/achyu-dev/AfterHours/issues/10) and
[#12](https://github.com/achyu-dev/AfterHours/issues/12), Codex tested
the trusted closure workflow against a local API and checked contribution
forms and dependency updates. See the [local verification record](issues-10-12.md).

### Automate · 2026-12-25

For [#13](https://github.com/achyu-dev/AfterHours/issues/13), Codex added
three project skills and six contributor roles. The [discovery record](issue-13.md)
covers direct invocation, Git checkouts without working links and role tools.

### Build and test · 2026-12-26

For [#14](https://github.com/achyu-dev/AfterHours/issues/14),
[#15](https://github.com/achyu-dev/AfterHours/issues/15) and
[#16](https://github.com/achyu-dev/AfterHours/issues/16), Codex combined
versioned SQLite storage, typed fixtures and a reversible local approval.
The [verification record](issues-14-16.md) covers rollback, concurrency,
untrusted data and browser behavior.

For [#17](https://github.com/achyu-dev/AfterHours/issues/17) and
[#18](https://github.com/achyu-dev/AfterHours/issues/18), Codex added
read-only profile reloads and a limited offline assistant. The
[verification record](issues-17-18.md) covers profile isolation, follow-ups
and session timer approvals.

For [#19](https://github.com/achyu-dev/AfterHours/issues/19) and
[#20](https://github.com/achyu-dev/AfterHours/issues/20), Codex added
optional local paraphrases and scoped history controls. The
[verification record](issues-19-20.md) covers inference failures, privacy,
concurrent updates, transactional clearing and browser recovery.

### Movie journey · 2026-12-27

The [combined verification record](issues-20-24.md) covers #20 through
#24. Codex connected history to real local decisions, resolved cast clues
and tested calendar boundaries, approval races and a browser restart.

### Movie providers · 2027-01-02

The [provider verification record](issues-25-26.md) covers the synthetic
TMDB and Jellyfin searches, dependency upgrades and browser timing fix.

## Adding evidence

1. Add a dated entry under the relevant stage. Summarize the request, actual
   Codex capabilities, model if observable or `unknown`, decision and sources.
2. Link the issue, changed files or commit, PR and actual check results when
   available. Record review findings, fixes, skips and the next unverified step.
3. Use fictional inputs and sanitized outcomes. Keep credentials, private
   profiles, personal calendars and raw transcripts out of this log.
