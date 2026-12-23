# Private file boundaries and contributor guidance

2026-12-23 · [Issue #2](https://github.com/achyu-dev/AfterHours/issues/2) ·
[Related PR and check history](https://github.com/achyu-dev/AfterHours/pulls?q=is%3Apr+head%3Adocs%2F2-private-file-boundaries)

## Task and decision

The owner requested implementation and a PR for the first contributor guide
and private file boundaries. Codex used repository inspection, web research,
file editing and terminal checks for Build, Test, Review and Document.
Model family GPT-6. Exact variant unknown.

Use a [root instruction file](https://developers.openai.com/codex/guides/agents-md/)
and reserve separate backend, frontend and test directories. Keep the root
environment example empty until the owner confirms names and purposes.
[Git ignore rules](https://git-scm.com/docs/gitignore) cover untracked paths.
Use [export-ignore](https://git-scm.com/docs/gitattributes) for Git archives
and [Docker context rules](https://docs.docker.com/build/concepts/context/)
for builds. Review found that common backup and alternate credential filenames
needed coverage. Expanded all three rulesets and reran verification.

## Verification

1. Ran `uv run --offline --no-cache --no-project --python 3.14 python -B -m unittest discover -s tests/integration -v`.
   Both tests passed. Git checked synthetic paths with `check-ignore --no-index`
   and `check-attr export-ignore`.
2. Built a temporary context containing only the ignore file, a scratch
   Dockerfile with `COPY . /` and empty synthetic files from the integration
   test. Ran `docker buildx build` with networking and caching disabled and a
   local output directory. Verified output paths only. All 67 private paths
   were absent and all four public paths remained.
3. Created a temporary Git index and object directory with synthetic empty
   blobs and the archive rules. Checked the member names from `git archive`
   against the same 71 paths. The same four public paths remained, including
   the root environment example.
4. Staged one named path in a disposable work tree and index. An unrelated
   synthetic edit remained unstaged. Walked through a missing credential mapping
   in the guide. Ask for the missing name or purpose, continue with fixtures
   and defer wiring and live checks. No credentials were needed.

Application suites, project lint, type checks, hooks, production builds and
Actions are not configured at this point. Recheck the actual application
build context and release contents when packaging is introduced.
