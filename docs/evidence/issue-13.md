# Project skills and contributor roles

2026-12-25 · [Issue #13](https://github.com/achyu-dev/AfterHours/issues/13)

The owner requested only the contributor workflows and a PR into `dev`.
Codex used Git, GitHub CLI, web research, the skill creator validator and
the installed Codex CLI. Model family GPT-6, exact variant unknown.
Both prerequisite issues were closed. Work started from `50ef298`.

## Decisions

1. Keep the [three source files](../../.codex/skills) under `.codex/skills/`.
   [Codex skill discovery](https://developers.openai.com/codex/skills/)
   supports linked directories under `.agents/skills/`. The
   [root instructions](../../AGENTS.md#choose-a-project-skill) link to the
   originals so a direct request still works if discovery is unavailable.
   See [project instruction scope](https://developers.openai.com/codex/guides/agents-md/).
2. The [role guide](../../.github/CONTRIBUTING.md#contributor-roles) lists
   six [GitHub profiles](../../.github/agents). Following the
   [custom agent reference](https://docs.github.com/en/copilot/reference/custom-agents-configuration),
   every role declares its tools. Planning, review and CI investigation use
   read and search. Implementation and documentation add editing. Only the
   tester has shell execution, which requires a trusted checkout.

## Discovery and direct invocation

1. Queried `skills/list` using the [Codex app server](https://developers.openai.com/codex/app-server/)
   from CLI 0.180.0 with an isolated home. Both the repository root and
   `frontend/` returned each enabled project skill once with no load errors.
   This client also found the originals before the links were added.
2. To isolate link discovery, a disposable Git fixture put a fictional skill
   outside both standard locations. Only a relative link from `.agents/skills/`
   exposed it. Both working directories found the skill.
3. Sent a direct `afterhours-quality` skill input and a fictional keyboard
   retry question through the installed client to a loopback request
   recorder. The request included the prompt and skill instructions.
   Repeated the check after a temporary Git checkout with `core.symlinks=false`
   materialized the links as ordinary text. The original skill path worked
   in both cases. The example calls for a functional browser test.
4. The recorder stopped before inference. These checks establish discovery
   and instruction loading. They do not measure model responses or verify
   hosted agent availability. No hosted agent was launched.

## Quality checks

The [existing hook fixture](../../tests/integration/test_pre_commit.py)
covers broken links and Markdown metadata preservation. The checks above
exercise the installed client separately so CI needs no Codex account.

1. The skill creator validator accepted all three formatted skills. Parsed
   all six profile headers and compared tool lists with their roles.
   Checked 45 relative links and anchors, three Git directory links and
   the new instructions for unrelated sample references. All passed.
2. Locked installs, [pre-commit](https://pre-commit.com/) with
   `--all-files` and the production build passed. Test discovery counted
   9 unit, 3 functional and 27 integration cases. All three suites passed.
   Playwright used its Ubuntu fallback browser build for this host.
