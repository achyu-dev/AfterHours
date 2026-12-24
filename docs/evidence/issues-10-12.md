# Pull request enforcement and contribution tools

2026-12-24 · [Issue #10](https://github.com/achyu-dev/AfterHours/issues/10)
and [issue #12](https://github.com/achyu-dev/AfterHours/issues/12)

The owner requested local changes on the branch for
[PR #67](https://github.com/achyu-dev/AfterHours/pull/67). The branch
already contains [read-only CI](issues-8-9.md). Codex used Git, the GitHub
CLI, web search, file editing and local test runners. Model family GPT-6,
exact variant unknown.

## Decisions and review

1. The [trusted workflow](../../.github/workflows/pr_policy.yml) follows
   GitHub's [security guidance](https://docs.github.com/en/actions/reference/security/securely-using-pull_request_target).
   It uses only the runner's Node runtime and a token with pull request
   write permission to [close a PR](https://docs.github.com/en/rest/pulls/pulls#update-a-pull-request)
   and [post the reason](https://docs.github.com/en/rest/issues/comments#create-an-issue-comment).
   The only event input is the PR number. No checkout, artifact, dependency
   installation or contributor text enters the script. Review identified
   a risk of logging API content on failure. The workflow emits fixed
   messages and distinguishes a failed explanation after closure.
2. The [contribution guide](../../.github/CONTRIBUTING.md) covers
   [issue linking](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/linking-a-pull-request-to-an-issue)
   and [review ownership](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners).
   GitHub confirmed the owner has admin access and `dev` is the default.
   Private vulnerability reporting was disabled. The
   [security policy](../../.github/SECURITY.md) uses a details-free
   contact request until the owner confirms a private channel. No
   unverified address was published.
3. The [Dependabot configuration](../../.github/dependabot.yml) uses
   [supported ecosystems](https://docs.github.com/en/code-security/reference/supply-chain-security/supported-ecosystems-and-repositories)
   with [weekly version updates](https://docs.github.com/en/code-security/reference/supply-chain-security/dependabot-options-reference)
   into `dev`. Security updates follow the default branch and repository
   settings. Dependency PRs receive the ordinary checks.

## Local verification

1. The [integration tests](../../tests/integration/test_pr_policy.py) ran
   the actual shell step with a synthetic token and a loopback API. All 13
   cases passed, including a release, fork, deleted source, invalid target,
   duplicate delivery, correction or closure between reads, mismatched
   metadata, API failure and a failed comment. See
   [local commands and timing limits](../../README.md#github-checks).
2. Checked the [issue forms](../../.github/ISSUE_TEMPLATE) against
   [GitHub's form syntax](https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/syntax-for-issue-forms)
   and the [PR template](../../.github/PULL_REQUEST_TEMPLATE.md) with
   fictional input. The `dev` example completed its issue. The `main`
   example retained the release handoff.
3. Checked [CODEOWNERS](../../.github/CODEOWNERS) against representative
   paths including itself. Matched the three root update entries to
   `pyproject.toml` and `uv.lock`, `package.json` and `package-lock.json`,
   and the Actions workflows. All six sample paths matched the owner rule.
   All 50 relative links and anchors in the reviewed guides, templates and
   evidence resolved locally.
4. Both workflows passed actionlint 1.7.12. Locked environment checks,
   full pre-commit hooks and the production build passed. The test runner
   covered 9 unit, 3 functional and 27 integration cases.

## Hosted limits

This verification is local. No real PR was closed or commented on, and no
settings changed. Hosted checks for this revision remain pending publication.
After merge to the default branch, verify workflow availability, GitHub's
form rendering, review requests and dependency update runs.
