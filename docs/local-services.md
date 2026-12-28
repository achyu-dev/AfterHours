# Local services

[Try the approval demo](../README.md#try-a-local-approval) with fictional
data. Only the explicit demo startup enables clock changes. The default
health service never initializes a database. All catalog results are
served locally. Public film facts accompany simulated viewing state.
No profile information leaves the device.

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
   after today. Movie proposals use the profile’s scheduling preferences.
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

## Movie planning

1. [Replay the journey](../README.md#replay-movie-night) in the fictional
   demo. The [catalog](../backend/cinema.py) joins role aliases to actors
   and cast lists. It checks story keywords, recognized language hints
   and sequel requests, then ranks by enabled preferences and viewing
   order. It recognizes a small vocabulary, with English, Spanish and
   French examples. This fixture cannot answer arbitrary movie queries.
   Multiple candidate actors require clarification. A new clue replaces
   old results, including when no actor can be verified.
2. Movie details carry a public source. Separate `LibraryState` records
   supply demo availability and watched status by item ID. Missing values
   remain unknown. The item link opens the in-page demo details. Cast
   and film links are optional browser visits to external sources. No
   API keys, provider accounts, web search or outbound requests are
   required for the demo. Private profile mode keeps agenda writes off.
3. The [planner](../backend/planner.py) searches the requested evening and
   up to 14 later days. It includes the active part of an overnight window.
   Boundaries use the profile’s IANA zone. Missing local times advance to
   the first valid minute. An ambiguous opening uses the earlier instant
   and an ambiguous closing uses the later instant. All-day end dates
   are exclusive. Subtract confirmed plans and padded busy intervals,
   ignoring exact mirrors of an owned plan by ID and time. Check full
   elapsed runtime in UTC. The first feasible start rounds up to a minute.
4. The [agenda](../backend/agenda.py) uses synthetic local calendar reads.
   The standard demo begins without external conflicts. Unreadable busy
   data blocks scheduling. No network operation runs in the transaction.
   A five-minute preview is bound to one session, operation and film,
   with a revision for edits. Confirmation checks the local grant,
   ownership, current preferences, calendar and other plans again.
   Changed availability or a stale revision requires a new proposal.
   A confirmed local change and its approval commit together.
5. `plans` stores UTC seconds, display zone, gap, film and reason, local
   ownership, revision, confirmation and local-only sync status. Saved
   matches and active dismissal IDs live separately in `movie_choices`.
   A dismissed ID stays suppressed after clearing the history log. **Agenda**
   shows confirmed plans and saved films. Type `show my agenda` to see
   confirmed plans. **Sample plan** remains a fictional date exercise.
6. The regular demo persists under `runtime/demo/`. The optional replay
   uses an isolated temporary folder, a fixed clock and the public
   example. Stop the replay to discard that store. Replay deadlines do
   not advance. Playwright uses a fresh temporary folder for each test
   and reuses it only for the restart inside that test.

## Local model setup

1. Check the [llama.cpp server](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md)
   with `llama-server --version` and `llama-server --help`. Use a build
   that supports schema-constrained chat completions and the flags below.
   This machine has an Ollama-bundled executable at
   `/usr/lib/ollama/llama-server`. Use its full path if needed. Other
   builds can have different flags and defaults.

2. Obtain a trusted instruction-tuned GGUF with a chat template. One
   optional CPU starting point is
   [Qwen2.5 0.5B Instruct](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF)
   with [Q4_K_M weights](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/tree/main)
   around 491 MB. Allow additional RAM for the runtime and context.
   Keep the file outside the checkout or in ignored `weights/`. The
   upstream [llama.cpp code license](https://github.com/ggml-org/llama.cpp/blob/master/LICENSE)
   is MIT. The example model card lists Apache 2.0. Review the exact
   model's terms and any packaging licenses before use or redistribution.
   AfterHours ships no weights. A manual download contacts the model host.

3. On a trusted single-user machine, choose the model with `-m` and keep
   the alias and port fixed. In a separate terminal, replace the example
   path with your local file. Use a clean server configuration with
   built-in tools, proxies and tunnels disabled.

   ```sh
   /usr/lib/ollama/llama-server -m /path/to/model.gguf --alias afterhours \
     --host 127.0.0.1 --port 8080 --ctx-size 2048 --parallel 1 \
     --offline --no-webui --no-slots --no-cache-prompt --log-disable \
     --cors-origins localhost
   ```

4. Start [the model-enabled demo](../README.md#try-local-paraphrases).
   To use a [private profile](../README.md#use-a-private-profile) instead,
   use `backend.demo:model_personal --factory` with the same API flags.
   No API key, account, OAuth redirect, GPU or paid endpoint is required.
   Never expose either service on a network. Other local processes can
   impersonate an unauthenticated loopback service.

5. [The adapter](../backend/llama.py) calls only
   `http://127.0.0.1:8080/v1/chat/completions`. An unmatched short English
   phrase and fixed classification instructions go to that local process.
   The app excludes profile data, history, item names, provider text and
   credentials from context. It skips structured input, numeric strings
   and common secret patterns. Never type secrets into chat. No tools,
   proxy, redirects, retry or automatic cloud fallback are enabled.

6. A [restricted schema](https://github.com/ggml-org/llama.cpp/blob/master/grammars/README.md)
   allows a request label and one of three introductions. The app validates
   both again, resolves IDs and dates, and supplies actual results. The
   model cannot approve, clear history, set timers or change plans.
   Inference runs outside SQLite transactions. The app rechecks the
   session and revision before using a prediction.

7. If unavailable, check that the server loaded the model at the expected
   port. For a timeout, try a smaller model or free CPU resources. A
   three-second socket timeout and a 64-token response limit keep requests
   short. Malformed responses indicate a contract or template mismatch.
   Incomplete responses can indicate truncation. Try the built-in controls
   instead. Stop the processes with Ctrl+C. No model is needed for tests.

## History and retention

Use [History in chat](../README.md#inspect-or-clear-history). In both modes
the database is `runtime/<mode>/afterhours.sqlite3`. Demo and live data are
separate. Entries show redacted summaries and timestamps in your browser's
local time. A legacy record without a recorded outcome time shows its
deadline instead.

| Category | SQLite source | Retention and effect of clearing |
| -- | -- | -- |
| Actions | `approvals` | Terminal outcomes and their cancelled plan records remain until cleared. Active plans, pending approvals and the current clock or timer stay intact. |
| Conversation references | `conversations` | One set per session. IDs expire after 30 minutes and are removed on replacement, cancellation, a later successful turn after expiry, session cleanup or explicit clear. Clearing invalidates old revisions and drops selections and draft dates. |
| Dismissals | `event_history` | Redacted dismissal outcomes remain until cleared. This history is independent of active suppression rules. |
| Notifications | `event_history` | Redacted delivery outcomes remain until cleared. Delivery receipts and deduplication must live separately. |

1. The [history service](../backend/history.py) accepts only the four
   named scopes. The current actor can inspect all sessions in this mode.
   It never reads profile files, message bodies or private titles into the
   list. A confirmed dismissal calls `record_event` in its transaction.
   Notification producers are future work. Never rebuild removed
   rows from caches, active work or delivery receipts.
2. Preview covers every page of one scope. `history_previews` stores
   one opaque key per session and scope, a count, fingerprint and deadline.
   It expires within five minutes. Replacement, cancellation, confirmation
   or session cleanup removes the old key. A changed snapshot requires
   a fresh review. Confirmation checks the session, scope, key and current
   rows in one [write transaction](https://www.sqlite.org/lang_transaction.html).
   Confirmed plans, saved films, subscriptions, permissions and pending
   work are preserved. A pending movie preview keeps the details needed
   for its own decision even when conversation references are cleared.
3. Clearing actions or references drops the visible chat log and refreshes
   other open chat tabs in the same mode. It does not remove other categories
   from SQLite. Clearing is logical deletion. Private backups and filesystem
   remnants are outside its scope.
4. A failed transaction rolls back. If the response is lost, choose
   **Refresh history** or reload the page to inspect the actual result.
   Avoid repeating the operation until you have verified the list. See
   [storage recovery](#storage-and-recovery) for persistent database errors.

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
