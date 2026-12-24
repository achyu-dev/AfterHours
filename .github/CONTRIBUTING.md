# Contributing to AfterHours

Read the [code of conduct](CODE_OF_CONDUCT.md) and [project instructions](../AGENTS.md).
Use [the issue forms](https://github.com/achyu-dev/AfterHours/issues/new/choose)
for reproducible bugs and proposed features. Keep credentials, private paths,
personal records, employer code and customer data out of reports, commits,
screenshots and logs. Use fictional inputs. Follow the [security policy](SECURITY.md)
for vulnerabilities.

## From issue to review

1. Read the issue, dependencies and discussion. Check for existing work.
   Contributions need a branch in `achyu-dev/AfterHours`. If you lack write
   access, discuss the issue with the owner before starting. Fork PRs and
   PRs with deleted source repositories are ineligible.
2. Verify the fetch and push URLs with `git remote -v`. Fetch the current
   base. Use one short-lived branch per issue, such as
   `git switch -c fix/23-timer-retry origin/dev` after `git fetch origin dev`.
   Target `dev` for routine work or `main` for an agreed release change.
   A release PR from `dev` to `main` is valid.
3. Follow [local setup](../README.md#quick-start) and
   [test setup](../README.md#run-the-tests). Run the
   [pre-commit checks and build](../README.md#before-committing) for every
   commit. Stage named files only. Inspect the staged paths and diff,
   including docs and [dated evidence](../docs/evidence/README.md).
4. Push the issue branch when authorized. Fill out the [PR template](PULL_REQUEST_TEMPLATE.md).
   Verify the current default with
   `gh repo view achyu-dev/AfterHours --json defaultBranchRef --jq .defaultBranchRef.name`.
   Use `Closes #N` only for work completed on that default branch.
   Otherwise use `Refs #N`. Record the issue in the release PR or owner
   handoff and verify closure after merge. With `dev` as default, a release
   into `main` uses `Refs #N`.
5. Open a draft for incomplete work. Address review comments on the same
   branch. Post `@codex review` only when requested and enabled. GitHub uses
   [CODEOWNERS](CODEOWNERS) from the base branch to request review when
   a PR is ready. The owner chooses the merge method and merges.

## Checking a pull request

1. Check **PR policy and quality** on the latest revision. Follow the
   [batch logs](../README.md#github-checks) to the first failing commit.
   Reproduce that revision locally before revising the branch. A successful
   **Branch push quality** run covers only a pushed tip. Never force-push.
2. If the PR was closed for its target, correct the base and reopen it.
   For a fork, arrange a same-repository branch with the owner. If checks
   are missing, inspect Actions permissions, conflicts and event delivery.
   Report failed, skipped and pending runs explicitly.
3. Rulesets are owner settings. To enforce review through a PR, require
   pull requests and **PR policy and quality** on both `dev` and `main`.
   Keep ordinary branch pushes available. Check active rules and bypasses
   before relying on enforcement. The workflow files alone cannot require
   a passing check before merge.

## Dependency updates

GitHub reads [Dependabot configuration](dependabot.yml) from the default
branch. Weekly version updates target `dev` for the root uv and npm
manifests and lockfiles, and for actions under `.github/workflows/`.
Review manifest and lockfile changes together. Verify action pins and
run the ordinary PR checks, including every introduced revision.

Security updates depend on repository settings and use the default branch.
The version update target does not redirect them. Revisit the targets if
the default changes. Dependabot workflows can have restricted token access.
Investigate a blocked run with the owner and keep the same merge criteria.
