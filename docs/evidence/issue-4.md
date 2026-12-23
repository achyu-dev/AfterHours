# Python backend and local health check

2026-12-23 · [Issue #4](https://github.com/achyu-dev/AfterHours/issues/4)

## Build and document

The owner initially requested a local implementation based on the latest
`dev`. Codex used Git, web search, file editing, uv and local HTTP
checks on `feat/4-local-health` from `bcc2e5b`. Model family GPT-6, exact
variant unknown.

1. Set Python 3.14 in `.python-version` and `pyproject.toml`. Keep direct
   dependencies in the manifest and exact resolutions in `uv.lock`.
   [uv's lock guidance](https://docs.astral.sh/uv/concepts/projects/sync/)
   explains why the lock check precedes frozen runs.
2. Use a [typed FastAPI response](https://fastapi.tiangolo.com/tutorial/response-model/)
   in [backend/main.py](../../backend/main.py). Expose only process liveness.
   Disable the OpenAPI route and generated documentation. The
   [startup instructions](../../README.md#quick-start) bind Uvicorn to loopback.
3. Use [Ruff](https://docs.astral.sh/ruff/settings/) with `py314` and
   [ty](https://docs.astral.sh/ty/reference/configuration/) with Python 3.14.
   Keep [TestClient's HTTP dependency](https://www.starlette.io/testclient/)
   in the development group. The health check needs no credentials or model.

## Test and review

1. Ran `uv lock --check` and `uv sync --locked` with uv 0.13.1 and CPython
   3.14.8. A new environment in a disposable directory with the same manifest,
   lock, backend and functional test also installed and passed that test.
2. In the disposable copy, `uv sync --locked --python 3.12 --no-python-downloads`
   rejected Python 3.12.13. Adding a direct dependency without updating the
   lock caused both lock checking and locked sync to fail as expected.
   The lock stayed unchanged.
3. Ran the [quality commands](../../README.md#check-the-backend). Ruff lint,
   formatting and ty passed. Pytest passed one functional and two integration
   tests. The [functional test](../../tests/functional/test_health.py) requires
   an exact JSON match so any extra configuration fields fail the test.
4. Started Uvicorn on `127.0.0.1:8000`. A real GET returned HTTP 200 with
   `{"status":"ok"}` and no server header. POST returned 405. The schema
   and documentation URLs returned 404. Stopped the process after verification.

Pre-commit is installed in the locked environment. Hooks, CI, container
packaging and frontend checks are separate work and were not run.

The owner confirmed the local check worked and requested
[PR #63](https://github.com/achyu-dev/AfterHours/pull/63). The sandboxed
pytest rerun stalled and was stopped. All three tests passed in a separate
local run outside the sandbox. No GitHub Actions workflows were configured.
