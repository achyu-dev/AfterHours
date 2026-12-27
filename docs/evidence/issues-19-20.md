# Local paraphrases and history verification

2026-12-26 · [Issue #19](https://github.com/achyu-dev/AfterHours/issues/19)
and [issue #20](https://github.com/achyu-dev/AfterHours/issues/20)

The owner requested one branch for both issues and a combined pull request. PR
[#71](https://github.com/achyu-dev/AfterHours/pull/71) merged and #18
closed. Codex started at `8bf7d0b` on `dev`. Work used the implementation
and quality skills, Git, the GitHub CLI, public documentation,
code edits, local commands, pytest and Chromium. Model family GPT-6,
exact variant unknown.

## Decisions and sources

1. [Server documentation](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md)
   and [grammar limitations](https://github.com/ggml-org/llama.cpp/blob/master/grammars/README.md)
   support the [adapter's](../../backend/llama.py) small object with two
   required string enums. The prompt describes both. Application code
   validates the answer and [rechecks the turn](../../backend/assistant.py)
   after releasing the database for inference. No provider text, prior
   messages, profiles, tools or arbitrary endpoint enter this request.
2. Local binary check only. Two Ollama-bundled executables reported
   `1.1.0-dev` (`59b716523`) and `0.1.0-dev` (`7e4c0a968`).
   Checked version and help, including host, port, model and alias. The
   [setup instructions](../local-services.md#local-model-setup) target
   the first build. Verified [upstream MIT terms](https://github.com/ggml-org/llama.cpp/blob/master/LICENSE)
   separately from the [Apache 2.0 example model](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF)
   and [file sizes](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/tree/main).
   No weights were accessed, downloaded or distributed. Real model accuracy
   and latency remain unverified.
3. The [history service](../../backend/history.py) binds the preview to
   the scope, local session, count, current records and expiry. It consumes
   the preview and removes the records in one [SQLite transaction](https://www.sqlite.org/lang_transaction.html).
   Operational state and display history have separate lifetimes. See
   [retention](../local-services.md#history-and-retention).

## Tests and review

1. [Synthetic model tests](../../tests/integration/test_local_model.py)
   compare model and built-in paths. They cover invalid output, invented
   capabilities, hostile provider prose, unavailable sockets, HTTP errors,
   timeouts and a concurrent change during inference.

2. [SQLite tests](../../tests/integration/test_history.py) exercise
   restart, rollback, stale or replaced records, cross-session and mode
   isolation, pending approvals and running timers. Stand-in tables check
   that clearing ignores future plans, subscriptions, receipts and work.
   Dismissal and notification producers remain future work.

3. [Browser checks](../../tests/functional/connection.spec.ts) exercise
   a failed read, retry, cancellation, confirmation and a stale follow-up.
   The initiating tab initially reloaded before showing its receipt.
   Reusing its broadcast channel fixed that. At 320 by 568 the confirmation
   controls required scrolling. Removing the repeated path on preview
   kept both buttons visible in the second Chromium check.

4. The first complete run found a formatting issue in the workspace type
   guard. Prettier corrected it. The repeated full pre-commit run passed
   both lock checks, formatting, lint, types, discovery and 115 tests
   (27 unit, 8 functional and 80 integration). The production build passed.
   All 85 local links and anchors in the changed documentation resolved.

## Handoff

See the [manual walkthrough](../../README.md#inspect-or-clear-history),
[combined pull request](https://github.com/achyu-dev/AfterHours/pulls?q=is%3Apr+head%3Afeat%2F19-20-local-model-and-history)
and [GitHub checks](https://github.com/achyu-dev/AfterHours/actions?query=branch%3Afeat%2F19-20-local-model-and-history).
