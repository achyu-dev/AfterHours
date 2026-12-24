# Web startup and API recovery

2026-12-23 · [Issue #5](https://github.com/achyu-dev/AfterHours/issues/5)

## Build and document

The owner asked Codex to update from `dev` after the previous merge and work
locally. Codex used Git, the GitHub CLI, web search, package metadata, file
editing and browser checks on `feat/5-web-shell` from `bf7ec3b` after
[PR #63](https://github.com/achyu-dev/AfterHours/pull/63). Model family
GPT-6, exact variant unknown.

1. Pinned [Node.js 24.24.0 LTS](https://nodejs.org/en/download/archive/v24.24.0)
   and npm 12.2.3 in [package.json](../../package.json). The npm release
   accepts Node 24 from 24.15.0. The project enforces both versions at
   installation and uses [npm ci](https://docs.npmjs.com/cli/v12/commands/npm-ci/)
   with the committed lockfile.
2. Checked [Next.js requirements](https://nextjs.org/docs/app/getting-started/installation)
   and published peer ranges. Next.js 16.5.3 accepts React 19. React DOM
   19.3.1 accepts React 19.3.1. Used [Tailwind's PostCSS setup](https://tailwindcss.com/docs/installation/framework-guides/nextjs)
   and bundled fonts and artwork locally.
3. Selected TypeScript 6.0.3 within the supported range of typescript-eslint
   8.77.0 (at least 4.8.4 and below 6.1). Followed the
   [compatibility guidance](https://typescript-eslint.io/users/dependency-versions/)
   and [typed linting guide](https://typescript-eslint.io/getting-started/typed-linting/).
   Used the [Next.js plugin](https://nextjs.org/docs/app/api-reference/config/eslint)
   directly with ESLint 10 and React Hooks rules to avoid incompatible
   peer ranges in the preset's dependencies.
4. Kept the display name in [one layout](../../frontend/app/layout.tsx).
   The [connection screen](../../frontend/app/page.tsx) uses a same-origin
   [route handler](https://nextjs.org/docs/app/getting-started/route-handlers)
   that exposes only success or failure. The [startup guide](../../README.md#quick-start)
   covers checking the connection and recovering without a reload.

## Test and review

1. Installed Node and npm in an ignored project cache. In a fresh temporary
   copy of the web sources, ran `npm ci --no-audit --no-fund`, `npm ls --all`
   and the [web checks](../../README.md#check-the-web-app). Dependency
   resolution, zero-warning lint, strict type checking, formatting, both
   Chromium tests and the production build passed. The build required a
   local run outside the restricted sandbox. Playwright used its Linux
   fallback browser build on this host.
2. The [functional tests](../../tests/functional/connection.spec.ts) use
   [Playwright routing](https://playwright.dev/docs/mock) and a
   [temporary web server](https://playwright.dev/docs/test-webserver).
   Verified keyboard navigation, dialog dismissal, retry from 503 to 204,
   retained focus and access to instructions after an interrupted request
   at phone width.
3. Started the production server on loopback with the API stopped. Confirmed
   the offline state, started the real FastAPI service and pressed Enter
   on Retry. The page showed a successful connection. Inspected portrait
   and landscape layouts, adjusted the illustrated shoreline and checked
   for overflow at widths from 320 to 1920 pixels. Stopped both servers.
4. In a disposable copy, changed only the Next.js requirement to 16.5.2.
   `npm ci` rejected the mismatched lock. After restoring the manifest,
   a Node script with a console warning failed lint with zero errors and
   one warning. A separate unhandled promise failed the typed rule. Assigning
   a number to a string failed `npm run typecheck` with TS2322.
5. During review, Next.js generated a nested contributor file on dev startup.
   Disabled generated agent rules and upgrade instructions in
   [next.config.ts](../../frontend/next.config.ts) to preserve the single
   root guide. Verified a clean run left the guide and TypeScript settings
   alone. ESLint now reads the Git ignore rules.
6. The backend lock check, locked sync, Ruff checks and ty passed.
   Pytest passed one functional test and two integration tests.

Verification was local in Chromium. Other browser engines remain unverified.
Hooks and CI are pending [#7](https://github.com/achyu-dev/AfterHours/issues/7)
and [#8](https://github.com/achyu-dev/AfterHours/issues/8).

## Pull request

On 2026-12-23 the owner requested publication. Codex repeated the clean
web checks and backend suite. All five tests and the production build passed.
[PR #64](https://github.com/achyu-dev/AfterHours/pull/64) targets `dev`.
GitHub confirmed the link to close #5 on merge. No hosted checks were
configured when the PR opened.
