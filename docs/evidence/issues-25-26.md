# Movie provider verification

2027-01-02 · [#25](https://github.com/achyu-dev/AfterHours/issues/25) and
[#26](https://github.com/achyu-dev/AfterHours/issues/26)

The owner requested one PR from the latest dev with both providers and the
updates from [#76](https://github.com/achyu-dev/AfterHours/pull/76) and
[#78](https://github.com/achyu-dev/AfterHours/pull/78). Codex used the
implementation and quality skills, Git, GitHub CLI, official documentation,
code editing, pytest and Playwright. The exact model variant is unknown.
The base was `c52dc92`. The prerequisite [#24](https://github.com/achyu-dev/AfterHours/issues/24)
was closed.

## Decisions and sources checked on 2027-01-02

1. [TMDB search](https://developer.themoviedb.org/reference/search-movie),
   [cast](https://developer.themoviedb.org/reference/movie-credits),
   [filmography](https://developer.themoviedb.org/reference/person-movie-credits)
   and [details](https://developer.themoviedb.org/reference/movie-details)
   informed the [catalog join](../../backend/tmdb.py). The
   [bounded reader](../../backend/movie_http.py) respects
   [rate limits](https://developer.themoviedb.org/docs/rate-limiting).
   The [setup guide](../movie-providers.md) records authorization, terms,
   credits and outgoing data. Only local aliases can select a public search.
2. Checked the Jellyfin 12.4.0 OpenAPI schema, the
   [authorization parser](https://github.com/jellyfin/jellyfin/blob/v12.4/Jellyfin.Server.Implementations/Security/AuthorizationContext.cs)
   and linked web router. [Matching](../../backend/jellyfin.py) rejects
   mismatched viewers and ambiguous editions. Provider reads run outside
   SQLite transactions. The assistant rechecks the session and revision.
3. Retained FastAPI 0.169.1 and DM Sans 6.0.0 from dev. Applied httpx2
   and httpcore2 2.18.2 and Instrument Serif 6.0.0 with their lock entries.
   The [#76 rerun](https://github.com/achyu-dev/AfterHours/actions/runs/52919304346/job/165021980510)
   exposed a missed Enter while the prior turn was pending. Reproduced
   with a delayed fictional response on httpx2 2.18.1. The test now
   [waits for the enabled button](https://playwright.dev/docs/actionability)
   before pressing Enter.

## Verification

- The [synthetic contract suite](../../tests/integration/test_movie_sources.py)
  passed 30 cases covering paging, public query isolation, localized titles,
  similar cast names, edition conflicts, runtime validation, expired access,
  outages, throttling and timeouts. A sandboxed client stalled. The bounded
  rerun with loopback access passed.
- The [browser suite](../../tests/functional/movie.spec.ts) passed twice
  across all three scenarios. The new case verifies the exact fictional
  item URL, stale state and loss of library access on refresh. The
  production build passed.
- Unit, functional and integration suites passed in the full hook run.
  The final-newline hook added one newline to the approved SVG. Verified
  the bytes and restaged it. See [branch checks](https://github.com/achyu-dev/AfterHours/actions?query=branch%3Afeat%2F25-26-movie-providers)
  for remote results.
- Credential mapping and authenticated verification remain pending.
  The adapters were exercised with synthetic responses only. No private
  environment files or accounts were accessed. Confirm a known film, a
  restricted viewer and a signed-in item link separately before claiming
  live compatibility.
