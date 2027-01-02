# AfterHours

AfterHours is a self-hosted assistant for planning your free time. It's designed
for one person running it on a computer or home server. The first goal is to
turn a half-remembered movie clue into a plan that fits your evening, then
help you reschedule if something comes up.

**Early development.** The web app shows your local time and checks the
connection to the API. The [offline assistant](#try-the-offline-assistant)
supports fictional suggestions, draft dates and session timers. You can
[review local history](#inspect-or-clear-history) and optionally
[use a local model](#try-local-paraphrases) for paraphrases. The
[approval demo](#try-a-local-approval) saves a clock preference. A
[movie walkthrough](#replay-movie-night) takes a cast clue through
confirmation to the local agenda using demo data.

See the [contribution guide](.github/CONTRIBUTING.md) for issues and pull
requests. Report vulnerabilities using the [security policy](.github/SECURITY.md).

## Quick start

Install Git, [uv](https://docs.astral.sh/uv/getting-started/installation/)
and [Node.js 24.24.0 LTS](https://nodejs.org/en/download/archive/v24.24.0).
The backend uses Python 3.14. You don't need an account, API key, personal
profile or AI model.

1. Clone the development branch and enter the project directory. If you
   already have this checkout, start at step 2.

   ```sh
   git clone --branch dev https://github.com/achyu-dev/AfterHours.git
   cd AfterHours
   ```

2. From the repository root, install Python if needed, verify the lockfile
   and create the local environment.

   ```sh
   uv python install 3.14
   uv lock --check
   uv sync --locked
   ```

3. Start the API and leave this terminal running.

   ```sh
   uv run --frozen uvicorn backend.main:app --host 127.0.0.1 --port 8000 --no-server-header
   ```

4. Open [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health) in your
   browser. Expect HTTP 200 and this response.

   ```json
   {"status":"ok"}
   ```

   This confirms the API can answer requests. It does not check any external
   services. Only `GET /health` is available, so visiting `/` returns 404.
   Keep port 8000 available for this API so the web app can reach it.

5. Open a second terminal in the same project directory. On Linux x64,
   you can [use the project's virtual environment](#use-node-through-venv-on-linux-x64)
   to keep your system Node version. If you use nvm, run
   `nvm install` and `nvm use` to select the version in `.nvmrc`. Check for
   Node.js `v24.24.0` and npm `12.2.3`. If npm differs under nvm, run
   `npm install --global npm@12.2.3` for the selected Node version before
   running `npm ci`.

   ```sh
   node --version
   npm --version
   npm ci
   npm run dev
   ```

6. Visit [the web app](http://127.0.0.1:3000). After a brief check, expect
   **Local API connected**. To try recovery, stop the API with Ctrl+C and
   refresh the page. Open **Setup guide** for restart instructions. Press
   Escape to close it. Restart the API, then Tab to **Retry** and press
   Enter. The status should update without a page reload.

7. Press Ctrl+C in each terminal to stop the servers. To restart, repeat
   step 3 and run `npm run dev` in the second terminal. To try the production
   version, run `npm run build` followed by `npm start` in that terminal.

### Use Node through `.venv` on Linux x64

If the `npm-lock` hook reports `EBADENGINE` because your system uses
Node 22, you can keep the pinned tools in this checkout. Once linked,
`uv run` selects them automatically. No manual `PATH` export is needed.

**One-time setup.** From the repository root after `uv sync --locked`,
use an existing npm installation to populate the ignored tool cache.
Skip the install if the pinned tools are already cached.

```sh
mkdir -p .cache/afterhours-tools
npm install --prefix .cache/afterhours-tools --save-exact --ignore-scripts \
  --no-audit --no-fund node-linux-x64@24.24.0 npm@12.2.3
for tool in node npm npx; do
  if [ ! -e ".venv/bin/$tool" ] && [ ! -L ".venv/bin/$tool" ]; then
    ln -s "../../.cache/afterhours-tools/node_modules/.bin/$tool" ".venv/bin/$tool"
  fi
done
```

**Daily use.** With `(afterhours)` active, run `npm` and Git as usual.
In a fresh Bash or Zsh terminal, run `source .venv/bin/activate` first
if you want to use those commands directly. Without activation, use
`uv run` from the repository root.

```sh
uv run --frozen node --version  # v24.24.0
uv run --frozen npm --version   # 12.2.3
uv run --frozen pre-commit run npm-lock --all-files
uv run --frozen npm run dev
```

**Recovery.** If you recreate `.venv`, repeat the link loop. If you
delete `.cache/afterhours-tools`, repeat the install. Both directories
are ignored by Git, so a fresh clone needs the one-time setup.

## Try the offline assistant

1. Use the tool versions in [Quick start](#quick-start). Stop the health
   server if it is already running. From the repository root start the
   fictional demo API.

   ```sh
   uv sync --locked
   uv run --frozen uvicorn backend.demo:app --host 127.0.0.1 --port 8000 --no-proxy-headers --no-access-log
   ```

2. In another terminal run `npm ci`, then `npm run dev`. Open
   [the assistant](http://127.0.0.1:3000/chat) using that exact origin.
   The limited parser works with no model, network provider or credentials.

3. Type `show ideas`, then `tomorrow`. Expect a question about which item
   you mean. Type `the first one`, `what about tomorrow?`, then
   `actually, move that to Friday`. Check the selected title and corrected
   date. Choose **Cancel** and ask for `the first one` again. The prior
   selection should be gone. **Sample plan** provides a fictional plan for
   the same follow-ups. Dates are drafts. No calendar is written.

4. Try **Timer** or type `timer for 5 minutes`. Correct the length with
   `timer for 2 minutes`. Review the preview, then confirm or cancel it.
   A confirmed countdown survives page reload during this local session.
   It has no background notification or delivery. Use **Stop timer** and
   confirm to end it early.

5. Open **Settings** to check the fictional [example](USER.example.md).
   The demo always reads that public example. Never put personal details
   there. Follow [private profile setup](#use-a-private-profile) to try
   changes in an ignored local file.

## Inspect or clear history

1. Start the [offline assistant](#try-the-offline-assistant). Try
   **Sample plan**, then open **History** in chat. Choose **Conversation
   references** to see when the local session last used its selection.
2. Choose **Preview clear**. Check the category, database mode and total.
   The preview covers that category across all pages and sessions in
   the current mode. Choose **Cancel** and verify the record remains.
3. Preview again and choose **Confirm clear**. This removes the selected
   history permanently. Close the dialog and type `move that to Friday`.
   Expect a clarification. A running or pending timer stays available.
4. Try **Actions** after confirming a plan or demo timer. **Dismissals**
   lists confirmed movie dismissals. Notifications have no producer yet.
   See [retention and recovery](docs/local-services.md#history-and-retention)
   before clearing real data.

## Try local paraphrases

The default demo requires no weights. To use your own small GGUF model,
follow [local model setup](docs/local-services.md#local-model-setup).
With that server on loopback port 8080, stop the previous demo API and run

```sh
uv run --frozen uvicorn backend.demo:model_demo --factory --host 127.0.0.1 --port 8000 --no-proxy-headers --no-access-log
```

Refresh [chat](http://127.0.0.1:3000/chat). Try `Could you suggest a way to spend my evening?` then `I'd like the top pick`. Look for **Local model**
in the checked source. A small model can misclassify a request. Confirm
the interpretation before continuing. Stop the model and repeat the first
question to exercise the failure path. **Show ideas**, `the first one` and
timer controls still work. Restart the regular demo API to turn inference off.

## Use a private profile

1. On a trusted single-user machine, copy `USER.example.md` to the
   repository root as `USER.md` only if you have no existing profile.
   Keep the original example fictional. Never include credentials.

   ```sh
   test -e USER.md || cp -n USER.example.md USER.md
   git check-ignore USER.md
   ```

2. Stop the demo API and explicitly select private profile mode.

   ```sh
   uv run --frozen uvicorn backend.demo:personal --factory --host 127.0.0.1 --port 8000 --no-proxy-headers --no-access-log
   ```

3. Refresh [the assistant](http://127.0.0.1:3000/chat). Edit the local
   profile in your editor. Choose **Settings** and **Reload profile**.
   Try a fictional city change, then an invalid timezone such as
   `Invalid/Example`. The last valid display should remain. Restore the
   valid timezone and reload again.

The file is read-only to the app. Recognized settings appear in your local
browser. Unknown sections stay private. This mode uses its own session
store and fictional catalog. Timer and clock changes are disabled.
See [profile syntax and session retention](docs/local-services.md#profiles-and-conversation).

## Try a local approval

Use the same locked Python and Node.js setup as in [Quick start](#quick-start).
No SQLite server, account, provider credentials or model is needed.

1. Stop any process you started on port 8000. Start the demo API from the
   repository root. It creates an isolated SQLite database on first use.

   ```sh
   uv sync --locked
   uv run --frozen uvicorn backend.demo:app --host 127.0.0.1 --port 8000 --no-proxy-headers --no-access-log
   ```

2. From another terminal in the same directory, run `npm ci` and
   `npm run dev`. Open [the clock demo](http://127.0.0.1:3000/demo).
   Use this exact origin. The API rejects requests from other hosts and ports.

3. Check the fictional movie title, source and age. A new demo starts at
   **9:30 PM**. Select **Preview format change**, review the before and
   after values and select **Cancel**. The time should look the same.

4. Preview again and select **Confirm change**. Expect **21:30**. Restart
   the demo API and reload the page to verify persistence. Confirming the
   reverse change restores the first format.

5. Open two tabs and preview in both. Confirm in one tab, then try the
   other. The older preview should fail. Reload to see the saved value.
   Previews expire after at most five minutes.

The clock page only changes the display format of a fictional screening.
The home page clock and personal calendars are unaffected. See the
[storage, permissions and provider guide](docs/local-services.md) for
recovery, retention, security boundaries and fixture checks. Stop both
servers with Ctrl+C before running tests.

## Run the tests

1. Start in the Git checkout root with the Python, Node.js and npm versions
   from [Quick start](#quick-start). Install the locked dependencies and the
   Chromium test browser. Repeat the browser install after Playwright updates.

   ```sh
   uv sync --locked
   npm ci
   npm exec -- playwright install chromium --only-shell
   ```

2. Stop the development server and local API before a functional or full
   run. Playwright starts Next.js on port 3105. One worker runs the browser
   files in sequence because each uses the same API port. The demo uses a
   temporary SQLite store. The keyboard test needs
   port 8000 free so it can observe a failed connection, start FastAPI,
   retry from the browser and shut down its own server.

3. Pick one command. The full run includes all three categories once.

   | Scope | Command | What it checks |
   | -- | -- | -- |
   | Unit | `npm test -- unit` | Isolated logic and components, including how the web route handles malformed responses |
   | Functional | `npm test -- functional` | Visible UI, API and CLI behavior, including Chromium recovery |
   | Integration | `npm test -- integration` | Real boundaries such as Git file rules and test discovery |
   | All | `npm test` | Every category across pytest, Vitest and Playwright |

4. To inspect discovery without executing test bodies, run `npm test -- --list`.
   Use `npm test -- functional --list` to narrow it to one category. Each line
   gives the runner, file and case. The command checks collection against
   the expected files and rejects repeated names in a file.

### Where tests go

Use one root `tests/` tree. The [test command](scripts/run_tests.py) checks
tracked and untracked source filenames before running any category. It rejects
misplaced tests, including tests alongside application code.

| Runner | Filename | Directories under `tests/` |
| -- | -- | -- |
| pytest | `test_*.py` or `*_test.py` | `unit/`, `functional/`, `integration/` |
| Vitest | `*.test.ts` or `*.test.tsx` | `unit/`, `integration/` |
| Playwright | `*.spec.ts` | `functional/` |

Keep fixtures and helpers in `tests/support/` or a pytest `conftest.py`.
Give helpers plain names such as `local-api.ts`. Check existing cases before
adding one. The [review rules](AGENTS.md#layout-and-checks) explain how to
distinguish overlapping scenarios.

## Before committing

1. Complete [test setup](#run-the-tests). Install the Git hook once in each
   checkout from the repository root.

   ```sh
   uv run --frozen pre-commit install
   ```

2. Use Node.js 24.24.0 and npm 12.2.3 in the terminal that runs Git. For
   `EBADENGINE` in `npm-lock`, check the [local Node setup](#use-node-through-venv-on-linux-x64).
   Stop the local web and API servers. Run the production build before
   committing.

   ```sh
   npm run build
   ```

3. Stage the files you intended to change and review `git diff --cached`.
   On every commit, including documentation edits, the hook checks both
   lockfiles, Python and web lint, formatting, types and test discovery.
   It runs all three test categories once. The npm lock check uses a dry
   run. Run `npm ci` again after changing web dependencies.

4. A failed check or automatic fix blocks the commit. Whitespace, final
   newlines and Markdown can change on disk. The Markdown formatter keeps
   YAML front matter. Fix reported YAML, TOML, symlink or Python debugger
   problems and keep files over 500 KiB out of the commit.

5. Compare staged and unstaged changes. For example, if the formatter
   changed only the README, review and restage the intended changes.

   ```sh
   git status --short
   git diff -- README.md
   git add -p -- README.md
   git diff --cached
   uv run --frozen pre-commit run --show-diff-on-failure
   ```

6. Retry the commit after the checks pass. To reproduce a full checkout
   check, use the following command. It checks all tracked files, including
   large files already committed. It includes the tests, so no separate
   test run is needed.

   ```sh
   uv run --frozen pre-commit run --all-files --show-diff-on-failure
   ```

## GitHub checks

The [workflow](.github/workflows/ci_checks.yml) reports **Branch push quality**
for each pushed branch tip, including new and nested branches. Deleting a
branch has no revision to check. **PR policy and quality** is the separate
pull request result.

1. Opening, reopening, updating, editing or marking a PR ready for review
   triggers validation. Drafts and target changes are included. Before
   checkout, the workflow requires the source repository to match the GitHub
   repository and the target to be exactly `dev` or `main`. A same-repository
   release from `dev` to `main` is allowed.
2. For each eligible PR event, the [revision checker](.github/scripts/ci.py)
   uses the event's base and head SHAs and full Git history. It partitions
   the introduced commits across up to 32 jobs. Each revision gets its own
   checkout, locked installs, full hooks and production build. Look for the
   failing SHA in the batch log. A passing tip cannot clear an earlier failure.
3. The final job requires successful jobs and an exact match between the
   expected SHAs and passing reports. A missing report, failed check,
   cancellation or unexpected skip prevents a passing result.

After [test setup](#run-the-tests), run these checks from the repository root
to exercise synthetic PR events, Git histories and missing reports locally.

```sh
uv run --frozen pytest -q tests/unit/test_ci_policy.py tests/integration/test_ci_checks.py
uv run --frozen pytest -q tests/integration/test_pr_policy.py
```

To check one committed revision from a fresh local clone, stop the web and API
servers first. Run this only for trusted code. The empty base selects push
mode. The checker removes the temporary clone and leaves the report in the
directory printed at the end.

```sh
head_sha=$(git rev-parse HEAD)
reports=$(mktemp -d)
uv run --frozen python .github/scripts/ci.py check "$head_sha" "" "$reports" 0
uv run --frozen python .github/scripts/ci.py verify "$head_sha" "" "$reports"
printf '%s\n' "$reports"
```

[GitHub event delivery](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#pull_request)
has limits. Merge conflicts can prevent PR runs, and GitHub may require
approval for fork workflows. A contributor can propose workflow changes,
so review those files before approving a run. This read-only workflow
does not close PRs or configure branch protection.

### Invalid pull requests

The separate [closure workflow](.github/workflows/pr_policy.yml) runs on
`pull_request_target` once it is available on the default branch. It covers
the same events as PR validation, including drafts and edits to any target.
It gives only pull request write access to a job that reads live GitHub
metadata. It never checks out code or downloads dependencies or artifacts.

For an invalid source or target, the job fetches the PR again before closing
it and posts the reason. It skips corrected or closed PRs. Missing information
or an API failure requires manual inspection. If the comment failed after
closure, check the current discussion before adding an explanation.

GitHub accepts the PR before the workflow runs. There is also a short race
between the final read and closure. [Event restrictions](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#pull_request_target)
can suppress runs for SHA-like branch names. Disabled Actions, limited token
permissions or service failures can leave an invalid PR open, including on
an unprotected target. Check the PR and Actions history before merging.

## Check the backend

Use these commands for Python quality checks from the repository root.

```sh
uv run --frozen ruff check .
uv run --frozen ruff format --check .
uv run --frozen ty check --error-on-warning
```

For Python-only debugging, `uv run --frozen pytest` runs the Python cases
already included in `npm test`.

If the lock check fails, make sure `pyproject.toml` and `uv.lock` come from
the same revision. Frozen commands use the existing lock without checking
for changes to the project requirements.

## Check the web app

After [test setup](#run-the-tests), check frontend code and the production
build from the repository root.

```sh
npm run lint
npm run typecheck
npm run format:check
npm run build
```

If `npm ci` reports inconsistent dependencies, check that `package.json`
and `package-lock.json` came from the same revision. Change `productName` in
[the layout](frontend/app/layout.tsx) to update the header and browser title.

## Replay movie night

Use the [quick start](#quick-start) dependencies. Stop any existing API
on port 8000. For a repeatable example, start a fresh temporary demo
on Monday, 28 December 2026 at 18:30 in Asia/Kolkata.

```sh
uv run --frozen python -m tests.support.demo_server --scenario movie
```

In another terminal run `npm run dev` from the repository root and open
[chat](http://127.0.0.1:3000/chat). The fixed clock is for planning tests.
Use the [regular demo](#try-the-offline-assistant) for ticking timers,
real dates and a persistent local agenda.

1. Choose the example question or type `Can you tell me a detective movie starring the guy who plays Iron Man?`. Check the actor, public sources
   and runtime. Library availability and viewing status are synthetic.
   **Library item** opens the matching demo record. External credit links
   contact the named public sites only when opened.

2. Type `the first one`, then `Why did you choose this?`. The first
   recommendation is *Sherlock Holmes* (2009).

3. Ask `Can I watch it tonight?`. The preview runs 21:30 to 23:38.
   The 128 minutes are the full runtime. The 15-minute gap separates
   activities. No gap is needed at the edge of an empty evening.
   Open **Agenda** to verify there is no hold before confirmation.

4. Choose **Confirm plan**, open **Agenda** and select **Why this plan?**.
   Try **Move to tomorrow** or **Cancel plan**. Both need another
   confirmation. Changes stay in local SQLite.

5. Stop the temporary server with Ctrl+C. Restart with `--scenario booked`
   and reload chat. Try `A mystery starring the masked pilot` for an
   ambiguous cast, then `Una película de misterio con Capitana Lumen`.
   Choose the 83-minute film. With tonight booked, the next option is
   Tuesday 21:30 to 22:53. Try **Another time**, **Save for later** or
   **Dismiss**. Confirming a save or dismissal creates no hold.

6. Stop both servers. Run the [browser replay](tests/functional/movie.spec.ts)
   with the test dependencies from [Run the tests](#run-the-tests).
   It preserves a temporary store for an API restart, verifies one confirmed
   plan and its explanation, then cleans up. Each test starts fresh.

   ```sh
   npm exec -- playwright test tests/functional/movie.spec.ts
   ```

See [film sources, scheduling and retention](docs/local-services.md#movie-planning).
Try the [TMDB and Jellyfin replay](docs/movie-providers.md) for a synthetic
catalog search, viewer-specific edition and simulated library outage.
Live account setup is pending. Google Calendar remains future work.

## How the project fits together

- [Architecture and privacy](docs/architecture.md) explains what stays local,
  what a connected provider receives and how approvals work. The design keeps
  the display name configurable so a rename won't affect saved plans.
- [Milestones](https://github.com/achyu-dev/AfterHours/milestones) show the
  path from the first movie search to a runnable release.
- [Contributor guide](AGENTS.md) covers issue selection, testing and safe
  handling of private files.
- [Codex evidence log](docs/evidence/README.md) records decisions, checks and
  remaining challenge requirements.
