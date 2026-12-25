---
name: afterhours-implement
description: Implement a selected AfterHours issue from prerequisite checks through a local change or an authorized pull request.
---

# Implement an AfterHours issue

## Instructions

1. Read the root `AGENTS.md` and the selected issue, discussion and
   dependencies. Map each acceptance criterion to an observable outcome.
   Flag missing prerequisites and continue independent work. If no issue is
   selected, recommend a ready issue and wait for selection.
2. Check status, both origin URLs and existing branches and PRs. Resume
   matching work or branch from the fetched `origin/dev` for routine work.
   Use `origin/main` for a requested release change. Preserve unrelated edits.
3. Research external decisions against current primary sources with public
   search terms. Record the date and links. For an integration, identify
   outgoing data and permissions. Use fictional inputs until the owner
   confirms variable names and authorizes live checks. Never inspect private
   files or request credential values.
4. Implement only the selected criteria. Keep policy checks and writes in
   tested application code. Exercise the failure path and keep an offline
   path. Update affected instructions and sanitized `docs/evidence/` records.
5. Follow the root quality checks. Review named staged paths before their
   contents. Stop on a private path. Fix failures before committing.
6. Keep delivery local unless authorized. For a PR, verify the same repository
   and a base of `dev` or `main`. Use `Closes #N` only for work completed on
   the actual default branch. Otherwise use `Refs #N` and track closure in
   the release or handoff. Use the PR template and keep incomplete work in
   draft. Report checks per category and any CI gaps.

## Success criteria

Trace each criterion to a change and verification or a precise blocker.
Hand the owner the branch, issue, evidence, remaining decisions and PR link
when available. Leave merging and selection of further work to the owner.
