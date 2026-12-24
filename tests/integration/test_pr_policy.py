"""Run the trusted workflow step against a synthetic loopback GitHub API."""

import json
import shutil
import subprocess
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from threading import Thread

import pytest
import yaml

WORKFLOWS = Path(__file__).resolve().parents[2] / ".github/workflows"
POLICY = yaml.safe_load((WORKFLOWS / "pr_policy.yml").read_text())
REPO = "example/afterhours"
PULL = f"/repos/{REPO}/pulls/17"
COMMENTS = f"/repos/{REPO}/issues/17/comments"


def snapshot(target="dev", source=REPO, state="open"):
    return {
        "number": 17,
        "state": state,
        "base": {"ref": target, "repo": {"full_name": REPO}},
        "head": {"ref": "dev", "repo": None if source is None else {"full_name": source}},
    }


def exercise(*reads, deliveries=1, comment_status=201):
    """Serve successive snapshots, retaining the final state across deliveries."""
    remaining = list(reads)
    calls = []
    comments = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            pass

        def respond(self, status, data):
            calls.append((self.command, self.path))
            self.send_response(status)
            self.end_headers()
            self.wfile.write(json.dumps(data).encode())

        def do_GET(self):
            if self.path != PULL or self.headers.get("Authorization") != "Bearer synthetic":
                self.respond(403, {})
                return
            current = remaining.pop(0) if len(remaining) > 1 else remaining[0]
            self.respond(503 if current is None else 200, current)

        def do_PATCH(self):
            if self.path != PULL or self.payload() != {"state": "closed"}:
                self.respond(400, {})
                return
            remaining[:] = [snapshot(state="closed")]
            self.respond(200, {**remaining[0], "merged": False})

        def do_POST(self):
            if self.path != COMMENTS:
                self.respond(404, {})
                return
            comments.append(self.payload()["body"])
            self.respond(comment_status, {})

        def payload(self):
            return json.loads(self.rfile.read(int(self.headers["Content-Length"])))

    step = POLICY["jobs"]["enforce"]["steps"][0]
    node = shutil.which("node")
    assert node
    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever, args=(0.02,))
        thread.start()
        try:
            results = [
                subprocess.run(
                    ["bash", "-eu", "-c", step["run"]],
                    env={
                        "PATH": f"{Path(node).parent}:/usr/bin:/bin",
                        "GITHUB_API_URL": f"http://127.0.0.1:{server.server_port}",
                        "GITHUB_REPOSITORY": REPO,
                        "PR_NUMBER": "17",
                        "GITHUB_TOKEN": "synthetic",
                    },
                    text=True,
                    capture_output=True,
                    timeout=10,
                )
                for _ in range(deliveries)
            ]
        finally:
            server.shutdown()
            thread.join()
    return results, calls, comments


def test_trusted_job_has_no_checkout_or_contributor_inputs():
    ci = yaml.safe_load((WORKFLOWS / "ci_checks.yml").read_text())
    assert POLICY["on"] == {"pull_request_target": ci["on"]["pull_request"]}
    assert POLICY["permissions"] == {"pull-requests": "write"}
    (job,) = POLICY["jobs"].values()
    assert set(job) == {"runs-on", "timeout-minutes", "steps"}
    (step,) = job["steps"]
    assert set(step) == {"name", "shell", "env", "run"}
    assert step["env"] == {
        "PR_NUMBER": "${{ github.event.number }}",
        "GITHUB_TOKEN": "${{ github.token }}",
    }
    assert "${{" not in step["run"]


@pytest.mark.parametrize(
    ("invalid", "reason"),
    [
        (snapshot("main", "fork/afterhours"), "source"),
        (snapshot(source=None), "deleted"),
        (snapshot("unprotected"), "target"),
        (snapshot("Dev"), "target"),
    ],
)
def test_invalid_pr_closed_once_with_explanation(invalid, reason):
    results, calls, comments = exercise(invalid, deliveries=2)
    assert all(result.returncode == 0 for result in results)
    assert calls == [("GET", PULL)] * 2 + [("PATCH", PULL), ("POST", COMMENTS), ("GET", PULL)]
    (comment,) = comments
    assert reason in comment


@pytest.mark.parametrize(
    "reads",
    [
        [snapshot("main")],
        [snapshot("other"), snapshot("dev")],
        [snapshot("other"), snapshot("other", state="closed")],
    ],
)
def test_valid_corrected_or_closed_pr_is_untouched(reads):
    (result,), calls, _ = exercise(*reads)
    assert result.returncode == 0
    assert calls == [("GET", PULL)] * len(reads)


@pytest.mark.parametrize(
    "unavailable",
    [
        None,
        {**snapshot(), "head": {}},
        {**snapshot(), "base": {"ref": "other", "repo": {"full_name": "another/repo"}}},
        {**snapshot(), "number": 18},
    ],
)
def test_unverified_second_read_stops_before_any_write(unavailable):
    (result,), calls, _ = exercise(snapshot("other"), unavailable)
    assert result.returncode != 0
    assert "Cannot verify PR metadata" in result.stderr
    assert calls == [("GET", PULL)] * 2


def test_failed_explanation_reports_partial_closure():
    (result,), _, _ = exercise(snapshot("other"), comment_status=403)
    assert result.returncode != 0
    assert "PR closed but explanation failed" in result.stderr
