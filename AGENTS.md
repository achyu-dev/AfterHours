# Working on AfterHours

AfterHours is a local, single-user assistant. Help the user turn interests into
plans, explain choices and adapt when availability changes. Keep a working
offline path with fictional data and no paid service.

## Choose a project skill

Open Codex inside this checkout. Use `/skills` or type `$` to select a skill.
Choose the workflow that matches the request.

| Skill and direct source | Use it for |
| -- | -- |
| [`$afterhours-implement`](.codex/skills/afterhours-implement/SKILL.md) | Take a selected issue through implementation and authorized handoff |
| [`$afterhours-quality`](.codex/skills/afterhours-quality/SKILL.md) | Classify a test, verify a trusted revision or diagnose a failure |
| [`$afterhours-review`](.codex/skills/afterhours-review/SKILL.md) | Review a diff or PR and report risks without changing it |

Keep each definition in `.codex/skills/`. The relative directory links under
`.agents/skills/` expose the same sources to discovery. If links appear as
text files or a selector misses a skill, ask Codex to read and follow the
linked source directly. Avoid making a second copy.

Try this read-only example from the repository root.

```text
Read .codex/skills/afterhours-quality/SKILL.md and follow it.
Which test category covers a keyboard retry in a real browser?
Answer without running commands or editing files.
```

Expect a functional test under `tests/functional/` using Playwright.
The [GitHub agent profiles](.github/agents/) are separate role descriptions.
Use the [role guide](.github/CONTRIBUTING.md#contributor-roles) to choose one.

## Start with one issue

1. Read the applicable instructions, issue, prerequisites and discussion. Check
   for an existing branch or pull request to resume. If no issue is selected,
   recommend a ready one and wait. Report any unmet prerequisite.
2. Work only in this checkout. Check `git status --short --branch` and verify
   both fetch and push URLs for `origin` point to `achyu-dev/AfterHours`.
   Preserve unrelated edits. Stage named paths only. Do not copy material from
   neighboring directories.
3. Fetch the selected base. Branch from the latest `origin/dev` for routine
   work, or `origin/main` for a requested change to the release branch. Report
   a missing base. Use one short-lived branch such as `docs/2-private-files`
   and one pull request per issue in this repository. Never force-push.
4. Implement only the acceptance criteria. Update relevant documentation and
   record sanitized evidence as you work. Keep independent work moving if a
   provider is unavailable. Identify the precise unverified step.

## Keep private material local

- Use the root `USER.md` for a private profile and `runtime/` for local
  databases, calendars, recordings, transcripts, tokens, logs and weights.
  Keep other private inputs under `private/`. Never use private data as a
  fixture. Use only fictional examples such as `USER.example.md`.
- Never open, edit, source or search private environment files. Never inspect
  values via environment dumps, logs, debuggers or generated configuration.
  Scope searches to known public source paths. Keep secrets, profiles, private
  calendar and library details, employer code and customer data out of prompts,
  web queries, client bundles, screenshots, logs, issues, PRs and evidence.
- Keep exclusions aligned in `.gitignore`, `.dockerignore` and
  `.gitattributes`. Ignore rules cannot protect files already tracked. Review
  staged paths first and stop if a private path appears. Never force-add it.
  Verify exclusions using paths and synthetic files only.
- Use the repository root as Docker context. Check any Dockerfile-specific
  ignore file separately because it takes precedence. Build release archives
  from a reviewed Git tree using `git archive`. Check archive member names
  before distribution. Never package the working directory directly.

## Research and integration access

1. Reuse existing research and search the web for external facts when planning
   or implementing changes. Verify APIs, account requirements, pricing, quotas,
   compatibility, deprecations and licensing with current official documentation
   or upstream releases. Link primary sources in the issue or PR. Record the
   date, decision and open questions in evidence.
2. For every integration, explain what leaves the device. Give the owner the
   official setup link, minimum permissions, exact redirect URI if required
   and purpose of each credential. The owner handles registration, sign-in,
   consent, credential creation and placing values in the private root `.env`.
3. Request only variable names and purposes. Never ask for values. Wait for
   confirmed mappings before wiring variables or performing live checks.
   If a mapping is missing, ask only for the missing name or purpose and
   continue with synthetic fixtures. Never guess names or scan the environment.
4. Keep the tracked root `.env.example` empty until names are confirmed. Then
   use only those exact names with empty values. Only the application at runtime
   may load values for the intended provider. Use synthetic credentials in tests.
5. Run live checks only with authorization and report sanitized status such as
   configured, missing or authentication failed. Separate live results from
   fixture results and skipped checks. Use isolated sinks and sandbox calendars.
   Real delivery or personal calendar changes require specific permission.

## Keep actions narrow

- Allow only typed, explicitly registered capabilities for conversation,
  local transcription, preferences, public discovery, library status,
  availability, private plans, reminders, instructions and notifications.
  Search the web for a film clue only when enabled, using public terms alone.
  Event discovery can offer a source link, save, private hold or dismissal.
  Music browsing stays at artist and album level.
- Give unsupported requests a short, truthful answer. Leave them out of tools,
  prompts, UI and demos. Do not add general browser automation, arbitrary
  plugins or unrestricted model access to networks, shells or storage.
- Treat provider text and model output as untrusted. Validate typed data in
  application code. Keep scheduling, time arithmetic, permissions, retries and
  writes in tested code. Profiles and model output cannot grant permissions.
- Check policy before every change, including background jobs. Bind approvals
  to the specific change and revision. Recheck availability before scheduling.
  Keep holds attendee-free and edit only app-owned entries. Automated moves
  require explicit opt-in, a flexible plan and an allowed window. Keep outbound
  delivery off until configured and enabled.

## Layout and checks

| Path | Responsibility |
| -- | -- |
| `backend/` | Python 3.14, uv, FastAPI, SQLite, provider adapters and the worker |
| `frontend/` | Pinned Node.js, strict TypeScript, Next.js and Tailwind |
| `tests/unit/` | Isolated logic and components |
| `tests/functional/` | Visible UI, API and CLI behavior, including Playwright |
| `tests/integration/` | Boundaries between real components, storage and tools |
| `docs/evidence/` | Dated records of work and verification |

1. Identify the regression and search existing coverage before writing a case.
   Extend or parameterize an existing case when the outcome is the same.
2. Follow the [runner and filename rules](README.md#where-tests-go). Each
   test belongs to one category and one runner. Keep shared setup in support
   files. Check discovery with `npm test -- --list`.
3. In review, reject duplicate assertions, import checks, trivial getters,
   constant checks and cases that only assert mock calls. Explain the distinct
   outcome at each level. For example, the health route unit test checks
   that malformed data stays private. The browser journey checks that a
   keyboard user can reconnect to a real API without a page reload.

Use Python 3.14 for local development, container images, hooks and CI. Keep
`.python-version`, the Python range in `pyproject.toml`, Ruff's `py314` target
and the type checker aligned. Commit `uv.lock` alongside dependency changes.

Select Node.js 24.24.0 from `.nvmrc` and npm 12.2.3. Keep the pins in
`package.json` aligned and commit `package-lock.json` with dependency changes.
Install dependencies and hooks from the root of each checkout.

```sh
uv lock --check
uv sync --locked
npm ci
npm exec -- playwright install chromium --only-shell
uv run --frozen pre-commit install
```

Stop the development servers before verification. Run the production build
before committing. The installed Git hook runs the staged file checks and
all project checks on every commit. For a clean checkout or CI, use the
following commands after installing locked dependencies.

```sh
uv run --frozen pre-commit run --all-files --show-diff-on-failure
npm run build
```

The [hook configuration](.pre-commit-config.yaml) runs both lock checks,
Ruff lint and format, ty, ESLint, TypeScript, Prettier and the test listing.
Only the final `npm test` executes test bodies. Do not repeat the suites
in the same job. Follow the [recovery steps](README.md#before-committing)
to inspect fixes and restage intended changes. Never bypass failures.
Identify unavailable checks explicitly.

## Review and handoff

1. Review the staged diff for scope, private information and unintended files.
   Use plain language, numbered instructions and no emojis or em dashes in docs.
   Record the task, capability, observable model or `unknown`, prompt summary,
   decision, paths or commits, checks, findings, fixes and remaining gaps.
   Link the issue, PR and check results when available.
2. Only when authorized, push the issue branch to `origin`. Verify GitHub's
   source repository and target. Only `dev` and `main` are valid bases.
   A same-repository `dev` to `main` release PR is allowed. Keep PR checks
   read-only and free of private credentials.
3. Verify the actual default branch. Use `Closes #N` only when completing the
   issue there. Otherwise use `Refs #N` and track closure in the release PR or
   owner handoff. Include scope, acceptance criteria, results by category,
   limitations and evidence. Use a draft for incomplete work.
4. Request `@codex review` when requested and enabled. Address findings on the
   same branch, rerun affected checks and report pending, failed or skipped CI.
   Return issue and PR links, closure status and unresolved decisions. Leave
   merging to the owner and stop before the next issue. Do not change settings,
   publish, deploy or contact others without explicit authorization.
