# Local services

[Try the approval demo](../README.md#try-a-local-approval) with fictional
data. Only the explicit demo startup enables clock changes. The default
health service never initializes a database. All catalog results are
fictional and no profile information leaves the device.

## Profiles and conversation

1. [Example startup](../README.md#try-the-offline-assistant) selects
   `USER.example.md`. [Private startup](../README.md#use-a-private-profile)
   selects only the root `USER.md`. The API accepts no client-supplied file
   path. Keep the service and browser on a trusted machine. Local processes
   can impersonate browser requests. Never expose this API on a network.
2. The [reader](../backend/profile.py) accepts UTF-8 Markdown up to 64 KiB.
   Use headings and bullets like the [example](../USER.example.md).
   List interests individually. Use comma-separated lists for modes,
   event topics and days. Days use Mon through Sun. Times use HH:MM,
   with 00:00 for midnight. End times before the start fall on the next
   day. Provide an IANA timezone, a gap of 0 to 240 minutes and yes or no
   for preferences. Permission requests cannot enable actions.
3. Missing fields use the displayed fictional defaults with a warning.
   The last valid snapshot stays in memory through a failed reload.
   On initial failure the app reports defaults. Reload only after saving
   a complete edit. Unknown sections remain in the file and are excluded
   from settings responses. The app never rewrites the profile.
4. `POST /local/workspace` opens a session. `POST /local/reload` refreshes
   the parsed settings. `POST /local/turn` validates a session revision and
   a [typed intent](../backend/intents.py). Text and button requests share
   one handler. Entertainment mode order ranks fixture choices. Relative
   dates use the selected timezone. A named weekday means the next occurrence
   after today. Scheduling preferences are visible for future planning.
5. The browser holds the last 12 exchanges in memory. SQLite keeps one
   conversation per session with up to three reference IDs, selection,
   draft date and timer state. Selections expire 30 minutes after listing.
   A new list replaces the old one. Session cleanup removes the associated
   conversation. Reloading discards visible messages. No raw chat or
   Markdown is inserted into SQLite.
6. A demo timer lasts 1 to 30 whole minutes and must fit inside the session.
   Starting, replacing or stopping one requires an exact preview and
   explicit confirmation. The policy checks the grant, session, deadline,
   previous timer and revision before consuming the one-use key. A corrected
   preview supersedes the old one. Cancellation discards the preview or
   clears the current draft. No timer is delivered after closing the page.

## Storage and recovery

1. [Database](../backend/storage.py) takes a root directory and a mode.
   Demo startup opens `runtime/demo/afterhours.sqlite3`. The separate
   `runtime/live/afterhours.sqlite3` path holds private-mode session state.
   Never share, link or commit either store. Use a local filesystem.
   Tests pass temporary roots for both modes. Python's `sqlite3` module needs
   SQLite 3.37 or newer for [strict tables](https://www.sqlite.org/stricttables.html).
2. Append a tuple of SQL statements to `MIGRATIONS` when a feature owns
   new state. Keep shipped migrations immutable. Initialization locks
   before reading `PRAGMA user_version`, applies missing statements in order
   and advances the version in the same transaction. A newer schema stops
   an older executable. Run `uv run --frozen pytest -q tests/integration/test_storage.py`
   after migration changes.
3. Before upgrading, stop writers and keep a private backup using the
   [SQLite backup API](https://docs.python.org/3.14/library/sqlite3.html#sqlite3.Connection.backup).
   On failure, the transaction rolls back. Stop the service, preserve the
   store and its journal files, check disk space, file permissions and the
   expected version. Correct the cause and restart with compatible code.
   If restoration is needed, verify the backup in a separate private location
   before replacing the stopped store. Never force the version counter or
   remove journals to bypass an error.
4. Writers use `BEGIN IMMEDIATE` and wait up to one second for contention.
   Keep network work outside the transaction. After a busy or interrupted
   request, reload current state before preparing a new change. Never
   blindly submit a second external write. Readers use separate read-only
   transactions.
5. Inject a [clock](../backend/clock.py) into services and workers.
   `SystemClock` supplies UTC instants. `ManualClock` advances by an elapsed
   duration. Persist deadlines as UTC epoch seconds. Keep an IANA zone
   alongside future recurring rules and convert for display with `local_time`.
   Install system IANA time zone data if the host lacks it.

## Approval boundary

Use only on a trusted, single-user machine. Local programs can make local
requests. Loopback protection cannot authenticate other operating system
users. Keep the service off the LAN and avoid proxies. The demo page blocks
framing. Its API checks the loopback peer, Host, exact Origin, JSON content
type and a custom header. Only the configured browser origin can use
credentialed CORS. Use `--no-proxy-headers --no-access-log`.

1. `POST /local/session` loads a fictional movie and the saved format.
   The browser receives an opaque HttpOnly, SameSite Strict session cookie.
   SQLite holds its digest, local actor and one-hour expiry. No provider
   secret is sent to JavaScript.
2. `POST /local/preview` accepts only a clock format, the expected revision,
   the registered action and target. The [policy](../backend/approvals.py)
   checks the session, actor, grant and ownership. Only the demo's first
   initialization grants the local actor access to its clock. Revocation
   invalidates pending previews even if the grant is later restored.
3. `POST /local/decision` accepts the preview and a confirm or cancel choice.
   The server rechecks the session and grant and matches the exact stored
   action, target, revision, old and new formats, deadline and one-time key.
   Applying the change consumes the approval, increments the revision and
   invalidates competing previews atomically. A cancellation consumes only
   that approval. Unsupported changes receive a brief refusal.
4. SQLite retains the format, revision and approval records including
   ownership and redacted outcomes across restarts. Expired sessions are
   pruned at session startup. Approval history stays local. No raw session
   token, profile, provider prose or transcript is stored in the database.
5. Future chat, form, integration and worker callers must use application
   policy at execution time. Text, Markdown and provider results cannot
   grant access. No generic execution endpoint is available.

## Add a provider

1. Select one of the typed [contracts](../backend/providers.py). The
   [offline registry](../backend/fixtures.py) covers film metadata, library
   status, availability, events, episodes, books, albums, transcription and
   disabled delivery. Inputs have fixed types. There is no plugin discovery.
2. Before connecting a real service, verify official documentation for
   endpoint availability, licensing, attribution, retention, pricing,
   quotas and retry limits. Document exactly what leaves the device,
   account setup, minimum scopes, redirects and variable names under the
   [owner setup rules](../AGENTS.md#research-and-integration-access).
   Wait for owner authorization. Keep adapter credentials server-side.
3. Implement the async `Adapter` call in trusted code. Map provider fields
   into domain data with a stable provider and item ID, attribution,
   offset-aware observation time and an optional public HTTPS link.
   Strip secrets and tracking parameters. Never execute returned text,
   follow source links automatically or promote a result into a write.
4. Register a typed `Endpoint` in `Providers` at application startup.
   Both fixture and network implementations use `fetch`. Use cancellation-
   aware I/O with its own timeouts. The default outer timeout is two
   seconds per attempt. Map transient responses to `TransientError` with
   a delay in seconds. Reads may retry once after timeout or HTTP 429,
   502, 503 or 504. Backoff is at least 250 ms. If a requested delay
   exceeds two seconds, stop. Delivery gets one attempt. Reconcile
   uncertain outcomes by key before considering another write.
5. A caller can pass a validated lookup result as a fallback for the same
   provider and item. The response retains source, observation time and
   age. Fallbacks and observations at least 15 minutes old are marked stale.
   There is no persistent provider cache. Always recheck availability
   before a future scheduling action.
6. Run `uv run --frozen pytest -q tests/integration/test_providers.py`.
   Add fictional responses for success, bad IDs, dates, URLs, durations,
   hostile text, timeouts, rate limits and unavailable services. Include
   an uncertain delivery case for a mutation. Keep live tests separate.
