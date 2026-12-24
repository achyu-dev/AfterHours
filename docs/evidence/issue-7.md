# Local commit checks

2026-12-24 · [Issue #7](https://github.com/achyu-dev/AfterHours/issues/7)

## Build and automate

The owner asked Codex to begin #7 after merging
[PR #65](https://github.com/achyu-dev/AfterHours/pull/65). Codex verified
that #6 was closed and branched from `dev` at `9ef4607` on
`chore/7-pre-commit`. Tools included Git, GitHub CLI, web search, file
editing, uv, npm and temporary Git checkouts. Model family GPT-6, exact
variant unknown.

1. The [hook configuration](../../.pre-commit-config.yaml) uses local
   commands with pre-commit 4.7.0. [uv.lock](../../uv.lock) pins
   [pre-commit-hooks](https://github.com/pre-commit/pre-commit-hooks/tree/v6.0.0)
   6.0.0, mdformat 1.0.0, mdformat-gfm 1.0.0 and
   [mdformat-frontmatter](https://pypi.org/project/mdformat-frontmatter/)
   2.3.0. Using the project environment avoids separate hook tool versions.
2. Set `always_run` and disabled filename arguments for each project check
   using [pre-commit's hook options](https://pre-commit.com/#creating-new-hooks).
   The [uv lock check](https://docs.astral.sh/uv/concepts/projects/sync/)
   precedes the project lint, type and test commands. The
   [npm ci dry run](https://docs.npmjs.com/cli/v12/commands/npm-ci/#dry-run)
   checks dependency resolution without replacing installed packages or
   running install scripts. Full installs still use `uv sync --locked` and
   `npm ci`.
3. The [test command](../../scripts/run_tests.py) lists cases before the
   separate execution step. Only `npm test` runs the test bodies. The
   production build remains a separate command. Updated the
   [commit and recovery instructions](../../README.md#before-committing)
   so contributors and future CI jobs can use the same checks.

## Test and review

1. Reviewed the discovery and private path tests. Neither exercised Git
   commit failures. Shared the [isolated Git setup](../../tests/conftest.py)
   and added [two integration cases](../../tests/integration/test_pre_commit.py).
   These use synthetic repositories and copy only public tooling files.
2. In a disposable checkout, a docs-only change broke a Python test. The
   installed hook blocked the commit and left the branch tip unchanged.
   After correcting and restaging the guide, the commit succeeded. The
   fixture records the three web script calls and the real Python test
   execution once per attempt. The main checkout runs the full web tools.
3. From a clean fixture with no staged additions, checked both stale locks,
   malformed YAML and TOML, a broken symlink, a 501 KiB tracked file and
   a Python breakpoint. All were rejected. Both lockfiles stayed unchanged.
   Whitespace, the final newline and a Markdown heading were repaired.
   The YAML header, including quoted values and the tool list, was preserved.
4. Installed the hook using `uv run --frozen pre-commit install`. The
   initial Markdown check normalized table delimiters and list spacing.
   Reviewed those changes, restaged and ran
   `uv run --frozen pre-commit run --all-files --show-diff-on-failure`.
   The full run and clean rerun passed. The main tree has no symlinks, so
   that file check ran only in the fixture. The production build passed.

The owner requested publication on 2026-12-24. Codex opened
[PR #66](https://github.com/achyu-dev/AfterHours/pull/66) into `dev`.
Verification is local. Hosted workflow validation and per-commit checks
remain in [#8](https://github.com/achyu-dev/AfterHours/issues/8) and
[#9](https://github.com/achyu-dev/AfterHours/issues/9).
