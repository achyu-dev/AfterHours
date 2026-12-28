# How AfterHours will plan an evening

The [web app](../README.md#quick-start) uses Next.js, TypeScript and Tailwind.
The browser supplies the local clock. Fonts and illustrations ship with the
app. One [display name](../frontend/app/layout.tsx) controls the page title
and header.

On startup or manual retry, the browser requests `/api/health` on the same
origin. The [web server](../frontend/app/api/health/route.ts) calls the fixed
loopback address `http://127.0.0.1:8000/health` with a three-second timeout.
It returns an empty 204 for a successful response with `status` equal to
`ok`, or an empty 503 otherwise. Browser headers and upstream errors stay
on their respective sides of this boundary. A failed check leaves the setup
guide and retry button available.

The [default FastAPI service](../backend/main.py) exposes only `GET /health`.
It reads no profiles and contacts no database or provider. The optional
[approval demo](../backend/demo.py) runs on the same port in a separate
startup mode. The [demo page](../frontend/app/demo/page.tsx) requests a
session, a preview and a decision directly from that loopback API. Typed
fixtures, UTC clocks, migrations and approval checks are described in
[local services](local-services.md).

The [chat page](../frontend/app/chat/page.tsx) sends text and forms to
one [assistant](../backend/assistant.py). The limited grammar covers
fixture choices, dates and session timers. An explicit private startup
mode enables read-only [profile loading](../backend/profile.py) in place
of the fictional example. Optional [local inference](local-services.md#local-model-setup)
classifies unmatched phrases with a small allowlist of outputs. A separate
[history service](local-services.md#history-and-retention) verifies an
explicit preview and confirmation before deleting activity. The
[catalog](../backend/cinema.py), [availability engine](../backend/planner.py)
and [local agenda](../backend/agenda.py) run the
[movie journey](../README.md#replay-movie-night) with fixture inputs.
Voice, live providers and conflict monitoring are future work.

## From a request to a change

One Python 3.14 application will expose a FastAPI service and run a dedicated
background worker. The boxes below describe responsibilities within that
installation.

```mermaid
flowchart TD
    Voice["Voice via local transcription"] --> App
    Chat["Text chat"] --> App
    UI["Dashboard"] --> App
    Worker["Background worker"] -->|Due request| App["Assistant service"]
    App --> Model["Local language model"]
    App --> Memory["Private memory"]
    App --> Planner["Scheduling engine"]
    Memory --> Profile["USER.md"]
    Memory -->|Read history| DB[("SQLite")]
    Planner -->|Read plans| DB
    Planner -->|Availability| Reads["Registered read adapters"]
    App -->|Discovery| Reads
    App -->|Proposed change| Gate{"Policy and approval checks"}
    Gate -->|Missing or stale| Ask["Ask or decline"]
    Gate -->|Authorized| Execute["Apply change"]
    Execute -->|Plan and job state| DB
    Execute -->|Approved effects| Writes["Calendar and delivery adapters"]
```

1. **Understand the request.** Push-to-talk produces an editable transcript
   locally with whisper.cpp. Submitting it follows the same path as typing.
   A small, replaceable llama.cpp model can propose a structured intent.
   The service validates it and asks about missing or ambiguous details.
   Forms and routine timers can work without a model.
2. **Check the evidence.** A movie query can use
   [TMDb credits](https://developer.themoviedb.org/reference/movie-credits)
   to connect a role to an actor. Only the configured library can establish
   local availability or watched status. Each result carries a source,
   identifier and observation time so the UI can explain a match and label
   stale information.
3. **Find a slot.** The planner combines local plans, busy intervals and
   preferred windows. It uses a replaceable clock, stores instants in UTC and
   keeps the IANA time zone for display and recurring schedules. It applies
   buffers separately from the runtime. A full evening yields a later option
   or a shorter alternative. The film's duration stays fixed.
4. **Check authority.** A suggestion has no scheduling effect. Approval
   covers one action, item, time and revision. The service rechecks permissions
   and availability just before committing. A changed proposal needs fresh
   approval. The local agenda shows whether an external sync is pending,
   confirmed or failed.
5. **Revisit the plan.** The worker reads due jobs from SQLite even when the
   browser is closed. It sends proposed changes through the same checks.
   A new conflict normally triggers a suggestion. Only an explicit rule can
   move an app-created flexible plan within the chosen window. Fixed plans
   stay put. Undo checks the original slot again.

Use stable internal IDs for records, provider links and job keys so changing
the name preserves ownership and history.

## Privacy and permissions

| Boundary | What can cross it |
| -- | -- |
| Browser to service | A submitted request or confirmed action. Protect state changes and OAuth callbacks. Credentials stay on the server. |
| Private memory to planner | Parsed preferences and relevant history. An invalid profile reload keeps the last valid settings. A profile cannot grant permissions. |
| Service to local model | Only the context needed to interpret the request. The model has no credentials, direct database access or unrestricted tools. |
| Public discovery | Relevant film terms and IDs. Optional web search uses only unresolved public clues with opt-in. Keep conversations, viewing history and calendar details local. |
| Calendar | Query selected calendars for busy intervals. With separate consent, write attendee-free holds to an app-created calendar. Modify only verified app-owned entries. |
| Notifications | Deliver locally by default. An external destination receives minimal content only after setup and opt-in. |

Register adapters explicitly. Treat provider text and model responses as
untrusted input. Validate IDs, links, durations and timestamps before using
them. Demo adapters supply fictional data through the same interfaces with
isolated storage and local effects. Keep private profiles, databases, tokens,
recordings and model weights out of source and release archives.

[Google Calendar scopes](https://developers.google.com/workspace/calendar/api/auth)
allow separate access for the user's availability and app-created calendars.
Verify the exact consent flow before connecting a live account. Follow the
[owner setup procedure](../AGENTS.md#research-and-integration-access) for
every integration.

## Failure and recovery

| When this happens | What the user should see |
| -- | -- |
| A connected calendar cannot be read | Mark availability unverified, block automatic writes and offer a retry. |
| The same confirmation arrives twice | Return the existing plan. A unique action key prevents a second hold. |
| A calendar write times out | Show pending sync. Check the external ID and revision before retrying. If the result remains uncertain, ask for review. |
| The worker restarts after a reminder was due | Recover the saved occurrence, check prior delivery and apply the missed-run policy. Show the last outcome and next run. |
| The old time is occupied during undo | Keep the current plan and offer another slot. Leave unrelated events untouched. |

Use short [SQLite transactions](https://www.sqlite.org/isolation.html) to
claim due work and record attempts. Keep network calls outside transactions.
Use timeouts and bounded backoff for transient failures. One scheduler owns
due jobs. If using APScheduler 3.x, follow its
[worker guidance](https://apscheduler.readthedocs.io/en/3.x/faq.html)
and avoid sharing a job store across scheduler processes. Exact overdue
handling is still open in [#30](https://github.com/achyu-dev/AfterHours/issues/30).

The [first end-to-end check](https://github.com/achyu-dev/AfterHours/issues/24)
uses a controlled clock to verify the movie suggestion, approval and
agenda after restart. [Conflict handling](https://github.com/achyu-dev/AfterHours/issues/35)
will extend that journey to the 10 PM interruption.
