# AfterHours

AfterHours is a self-hosted assistant for planning your free time. It's designed
for one person running it on a computer or home server. The first goal is to
turn a half-remembered movie clue into a plan that fits your evening, then
help you reschedule if something comes up.

**Early development.** The web app shows your local time and checks the
connection to the API. The assistant and movie planning demo are still planned.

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

5. Open a second terminal in the same project directory. If you use nvm, run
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

## Check the backend

After setup, run these commands from the repository root. The functional
test uses an in-process client, so you can stop the server first.

```sh
uv run --frozen ruff check .
uv run --frozen ruff format --check .
uv run --frozen ty check --error-on-warning
uv run --frozen pytest
```

The functional test checks the exact health response. The integration tests
check Git ignore and archive rules with fictional paths. To run one group,
append `tests/functional` or `tests/integration` to the pytest command.

If the lock check fails, make sure `pyproject.toml` and `uv.lock` come from
the same revision. Frozen commands use the existing lock without checking
for changes to the project requirements.

## Check the web app

1. Stop the development server. From the repository root, install the locked
   packages with `npm ci` if needed. Install the test browser on first use and
   after a Playwright update.

   ```sh
   npm exec -- playwright install chromium --only-shell
   ```

2. Run the checks. Playwright starts a separate server on port 3105 and
   simulates API responses, so the Python server can stay off.

   ```sh
   npm run lint
   npm run typecheck
   npm run format:check
   npm test
   npm run build
   ```

If `npm ci` reports inconsistent dependencies, check that `package.json`
and `package-lock.json` came from the same revision. Change `productName` in
[the layout](frontend/app/layout.tsx) to update the header and browser title.

## The first planned experience

> What's a detective movie starring the guy who plays Iron Man?

1. **Find the film.** AfterHours follows the cast credits to Robert Downey Jr.
   and suggests *Sherlock Holmes* (2009). It shows the source and runtime.
   If you connect Jellyfin, it can also check whether the film is available
   and whether you've watched it. Otherwise those details stay unknown.
2. **Ask if it fits tonight.** Suppose you're free from 9:30 PM to midnight.
   Starting at 9:30 PM, the 128-minute film ends at 11:38 PM. That leaves
   22 minutes before midnight. Asking the question leaves your agenda alone.
3. **Choose what happens.** Confirm the slot to see it in your agenda, pick
   another time, save the film for later or dismiss it.
4. **Handle a change.** If a 10 PM commitment comes up, AfterHours suggests
   a replacement and asks before moving movie night by default. The other
   commitment stays where it is.

The planned offline demo will use a fictional profile, library and calendar.
You'll be able to try the same decisions without a paid model or live accounts.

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
