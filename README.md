# AfterHours

AfterHours is a self-hosted assistant for planning your free time. It's designed
for one person running it on a computer or home server. The first goal is to
turn a half-remembered movie clue into a plan that fits your evening, then
help you reschedule if something comes up.

**Early development.** You can run the repository privacy checks today. The app,
calendar connections and offline demo are still planned.

## Quick start

You need Git, uv and Python 3.14. The checks use fictional file names and
require no accounts, credentials, personal profile or AI model.

1. Clone the development branch and enter the project directory.

   ```sh
   git clone --branch dev https://github.com/achyu-dev/AfterHours.git
   cd AfterHours
   ```

2. Run the integration tests from the repository root.

   ```sh
   uv run --no-project --python 3.14 python -B -m unittest discover -s tests/integration -v
   ```

3. Look for two passing tests and `OK`. One checks which paths Git ignores.
   The other checks the rules for excluding private files from Git archives.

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
