# PR policy and revision checks

2026-12-24 · [Issue #8](https://github.com/achyu-dev/AfterHours/issues/8)
and [issue #9](https://github.com/achyu-dev/AfterHours/issues/9)

## Build and automate

The owner requested one combined PR after [PR #66](https://github.com/achyu-dev/AfterHours/pull/66).
Codex verified the merge and started `ci/8-9-pr-and-push-checks` from
`dce520b` on `dev`. Tools included Git, GitHub CLI, web search, file editing,
actionlint and local test runners. Model family GPT-6, exact variant unknown.

1. The [workflow](../../.github/workflows/ci_checks.yml) validates GitHub
   metadata inline before checkout. This lets invalid PRs fail without
   loading a script from the incoming branch. It uses read-only contents
   permission, disables checkout credential persistence and pins actions
   to full release SHAs. See [GitHub's security guidance](https://docs.github.com/en/actions/reference/security/secure-use)
   and [event delivery limits](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#pull_request).
2. The [checker](../../.github/scripts/ci.py) uses
   [complete history](https://github.com/actions/checkout) and
   [Git reachability](https://git-scm.com/docs/git-rev-list) to exclude
   commits already in the base. The [PR commits API](https://docs.github.com/en/rest/pulls/pulls#list-commits-on-a-pull-request)
   stops at 250. Only batch numbers enter the matrix, keeping it below
   [Actions limits](https://docs.github.com/en/actions/reference/limits).
3. Each batch reports every SHA and continues after individual failures.
   Each revision gets a clean clone. The hooks supply all three test
   categories once. The final job recomputes the range and checks the
   downloaded reports against it. Push and PR results have distinct names.

## Test and review

1. The existing hook and discovery tests did not exercise event routing or
   Git history. The [policy cases](../../tests/unit/test_ci_policy.py) run
   the actual metadata step with synthetic inputs, including a release,
   both valid targets, a matching branch name on a fork, a missing source
   and invalid targets.
2. The [integration cases](../../tests/integration/test_ci_checks.py)
   exercise workflow ordering, permissions, nested pushes, 300 introduced
   commits, retargeting and a rewritten head. A small substitute command
   in two real Git clones fails the earlier revision and passes the tip.
   Missing, duplicate and skipped results all fail verification.
3. The first full run caught a missing type-checker import directory in
   the disposable hook fixture. Added that directory to the fixture and
   reran the checks. All 16 CI cases, actionlint 1.7.12, full hooks and
   production build passed. [Local reproduction](../../README.md#github-checks)
   covers the synthetic events and a clean single-revision run.

## Hosted verification

Codex opened [PR #67](https://github.com/achyu-dev/AfterHours/pull/67)
against `dev` with both issues linked. For `6fa21d6`, the
[branch push](https://github.com/achyu-dev/AfterHours/actions/runs/51600212245)
and [PR run](https://github.com/achyu-dev/AfterHours/actions/runs/51600214862)
each passed planning, the isolated revision check and the final report
check. A local clean clone also passed the production build and all 26
tests. The fork, invalid target and rewritten history cases used synthetic
inputs. No repository settings changed. Rulesets and invalid PR closure
belong to [#10](https://github.com/achyu-dev/AfterHours/issues/10).
