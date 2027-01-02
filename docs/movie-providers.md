# Movie providers

The regular demo and personal profile stay offline. The adapters support
read-only lookups. The account-backed startup path is pending owner confirmation
of private variable names and purposes. No external account is needed for this
replay.

## Try a synthetic search

1. Stop other servers on ports 3000 and 8000. Use the
   [project setup](../README.md#quick-start). Start this disposable API
   from the checkout root.

   ```sh
   uv run --frozen python -m tests.support.demo_server --scenario providers
   ```

2. In a second terminal run `uv run --frozen npm run dev` and open
   [chat](http://127.0.0.1:3000/chat). Choose the Iron Man example. Look
   for Sherlock Holmes, the 2009 release and the fictional viewer's unwatched
   129-minute edition. The public runtime is 128 minutes. **Why this film?**
   explains the cast connection. **Setup guide** includes movie credits.

3. Repeat the question. The replay simulates a library outage after the
   first lookup. Expect the public runtime, unknown watch status and no new
   item link. Try `Una película de misterio con Capitana Lumen` for a
   second cast and a Spanish title. Restart the API to reset the sample.

4. The synthetic library hostname ends in `.invalid`. Only the browser
   test intercepts the link and opens a fictional item. Public credit links
   open external sites if clicked. Stop both servers and run the checks.

   ```sh
   uv run --frozen pytest -q tests/integration/test_movie_sources.py
   uv run --frozen npm exec -- playwright test tests/functional/movie.spec.ts
   ```

## Owner setup for future live verification

Only the owner registers, grants access, signs in and creates credentials.
Keep values in the private root environment file. Share only the names
and purposes of variables. Neither integration requires an OAuth callback.
Confirm permission separately before a live check. Never put a token in
a web URL, frontend configuration or screenshot.

### TMDB

1. Register an application in [TMDB API settings](https://www.themoviedb.org/settings/api).
   Request only the [application read token](https://developer.themoviedb.org/docs/authentication-application).
   The server sends a Bearer header. No TMDB user session or account
   writes are needed.
2. Review the [terms](https://www.themoviedb.org/api-terms-of-use) and
   [attribution requirements](https://developer.themoviedb.org/docs/faq).
   Free access is for attributed non-commercial use. Obtain permission
   before commercial use or redistributing data or artwork. No posters,
   stills or downloaded catalog records ship with this project.
3. The setup guide uses a locally served [approved logo](https://www.themoviedb.org/about/logos-attribution)
   and the required notice. This product uses the TMDB API but is not
   endorsed or certified by TMDB.

### Jellyfin

1. Configure a [Jellyfin server](https://jellyfin.org/docs/general/installation/)
   with an HTTPS base URL, including any path prefix. Keep credentials,
   queries and fragments out of that URL. Use a [non-admin user](https://jellyfin.org/docs/general/server/users/)
   with access only to the intended movies. Disable management, downloads
   and playback where possible. A user session inherits the user's rights.
2. Use [user authentication](https://kotlin-sdk.jellyfin.org/guide/authentication.html)
   to obtain the intended user's ID and session token. Avoid a server-wide
   API key. Keep the password out of AfterHours. Revoke the session when
   finished. The browser must sign in independently to open an item.
3. The server sends a MediaBrowser authorization header, verifies the viewer
   with `GET /Users/Me`, then supplies their ID, movie filters and paging
   options to `GET /Items`. The client requests provider IDs and user data
   with `includeItemTypes=Movie` and `recursive=true` together, following the
   [12.0 filter change](https://jellyfin.org/posts/jellyfin-release-12.0/).
   The target is the [12.4.0 schema](https://api.jellyfin.org/openapi/jellyfin-openapi-stable.json)
   and [12.4 web client](https://github.com/jellyfin/jellyfin-web/blob/v12.4/src/components/router/appRouter.js).
   Other versions have not been verified.

## What leaves the device

- The [catalog adapter](../backend/tmdb.py) resolves known role aliases
  locally. Its public anchors are Iron Man, Black Widow and Harry Potter.
  The fictional Captain Lumen exists only in replay. TMDB receives a
  fixed public title, release year, language, page and numeric movie or
  person IDs. Full prompts, preferences, availability and library history
  stay local. Ambiguous actors need clarification. Search covers up to two
  pages and six candidate details. Titles, story terms and genres contribute
  evidence. Missing runtimes cannot produce a plan. Only normalized public
  results are cached in memory for ten minutes.
- The [library adapter](../backend/jellyfin.py) checks at most four pages
  of 100 visible movies. It discards the inventory after matching. An
  incomplete scan returns unknown. A provider ID takes priority over an
  exact normalized title and year. Conflicting years and multiple editions
  suppress the link. Only an explicit viewer-specific played flag establishes
  watch status. A verified edition supplies its own runtime when available.
  A link uses the configured origin and validated item and server IDs.
  No playback or library changes are requested.
- Cards show observation age. After 15 minutes they mark old data stale
  and hide the library link and watched state. Search again to refresh.
  Normalized matches, including edition status, can appear in local
  conversation context and confirmed demo plans under the existing
  [retention rules](local-services.md#movie-planning).
- Each HTTPS read uses a two-second socket timeout and a two-million-byte
  response cap. A ten-second lookup budget stops further requests. Redirects
  are rejected. A 429 pauses that reader according to Retry-After, with
  a one-minute fallback. Check the read token on authentication failure.
  A failed library lookup never turns into a missing or watched movie.
