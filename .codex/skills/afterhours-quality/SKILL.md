---
name: afterhours-quality
description: Verify an AfterHours revision, choose the right test category, or diagnose a local hook, discovery or production build failure.
---

# Check an AfterHours revision

## Instructions

1. Read `AGENTS.md` and the test and commit sections of `README.md`. For a
   classification or explanation request, answer from the rules without
   running tools that change the checkout.
2. Identify the behavior at risk. Use unit tests for isolated logic or
   components, functional tests for observable UI, API or CLI behavior and
   integration tests for boundaries between real components. Check existing
   coverage before adding a case. Give each outcome one runner and category.
3. For verification, review paths and use trusted code and fictional fixtures.
   Never inspect private inputs or expose logs or credentials. Confirm Python
   3.14 and the repository's Node and npm pins. Use locked installs and the
   documented Chromium setup. Stop project servers before the full run.
4. Run `uv run --frozen pre-commit run --all-files --show-diff-on-failure`
   and `npm run build` from the root. The hooks already check test discovery
   and run all three suites. Use `npm test -- --list` separately to diagnose
   collection. Inspect formatter changes before restaging named files.
5. Locate the first failed check and affected revision. Distinguish setup,
   discovery and product failures. Check current upstream documentation for
   tool behavior using sanitized queries. Keep fixes within the selected
   issue and report unrelated failures separately. Never bypass hooks.

## Success criteria

Give the owner the revision, commands, results by category and build status.
For a failure or skip, identify the affected behavior and next verification
step. Keep evidence sanitized. Leave publication and merging to the owner.
