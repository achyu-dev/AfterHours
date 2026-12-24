"""Check workflow wiring and real Git histories without contacting GitHub."""

import json
import re
import subprocess
import sys
from pathlib import Path

import ci
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = yaml.safe_load((ROOT / ".github/workflows/ci_checks.yml").read_text())
JOBS = WORKFLOW["jobs"]


def test_pr_gates_checkout_and_keeps_read_only_permissions() -> None:
    assert WORKFLOW["on"]["pull_request"] == {
        "types": ["opened", "reopened", "synchronize", "edited", "ready_for_review"]
    }
    assert set(WORKFLOW["on"]) == {"pull_request", "push"}
    assert WORKFLOW["permissions"] == {"contents": "read"}
    assert "secrets." not in str(WORKFLOW)
    assert "draft" not in str(WORKFLOW)
    gate = JOBS["plan"]["steps"][0]
    assert "run" in gate and "if" not in gate
    assert gate["env"] == {
        "SOURCE_REPO": "${{ github.event.pull_request.head.repo.full_name }}",
        "TARGET": "${{ github.event.pull_request.base.ref }}",
    }
    assert WORKFLOW["env"]["BASE_SHA"] == "${{ github.event.pull_request.base.sha }}"
    assert WORKFLOW["env"]["HEAD_SHA"] == (
        "${{ github.event.pull_request.head.sha || github.event.after }}"
    )
    assert JOBS["check"]["needs"] == "plan"
    assert JOBS["check"]["strategy"]["fail-fast"] is False
    for job in JOBS.values():
        assert "permissions" not in job and "continue-on-error" not in job
        for step in job["steps"]:
            action = step.get("uses", "")
            if action:
                assert re.fullmatch(r"[^@]+@[0-9a-f]{40}", action)
            if action.startswith("actions/checkout@"):
                assert "if" not in step
                assert step["with"] == {
                    "ref": "${{ env.HEAD_SHA }}",
                    "fetch-depth": 0,
                    "persist-credentials": False,
                }


def test_gate_fails_before_checkout_on_unsuccessful_or_skipped_jobs() -> None:
    result = JOBS["result"]
    assert set(result["needs"]) == {"plan", "check"}
    assert "always()" in result["if"]
    reject = result["steps"][0]
    assert reject["if"] == "needs.plan.result != 'success' || needs.check.result != 'success'"
    assert subprocess.run(["bash", "-eu", "-c", reject["run"]]).returncode != 0
    assert "ci.py verify" in result["steps"][-1]["run"]
    assert "PR policy and quality" in result["name"] and "Branch push quality" in result["name"]


@pytest.mark.parametrize("branch", ["dev", "main", "new/feature/nested"])
def test_branch_push_needs_no_pr(branch: str) -> None:
    assert WORKFLOW["on"]["push"] == {"branches": ["**"]}
    subprocess.run(
        ["bash", "-eu", "-c", JOBS["plan"]["steps"][0]["run"]],
        env={
            "GITHUB_EVENT_NAME": "push",
            "GITHUB_REF": f"refs/heads/{branch}",
            "HEAD_SHA": "a" * 40,
        },
        check=True,
    )


def test_pipeline_runs_all_suites_once_through_the_project_hooks() -> None:
    commands = [" ".join(command) for command in ci.CHECKS]
    hooks = yaml.safe_load((ROOT / ".pre-commit-config.yaml").read_text())["repos"][0]["hooks"]
    assert [cmd for cmd in commands if "pre-commit" in cmd or "test" in cmd] == [
        "uv run --frozen pre-commit run --all-files --show-diff-on-failure"
    ]
    assert [hook["entry"] for hook in hooks if hook["entry"] == "npm test"] == ["npm test"]
    assert commands[-1] == "npm run build"


def test_complete_history_retarget_and_rewritten_head(
    git_checkout: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(git_checkout)
    # Build a long linear history in one Git process.
    history = "".join(
        f"commit refs/heads/topic\ncommitter CI <fixture@example.invalid> {1700000000 + i} +0000\n"
        "data 1\nx\n"
        for i in range(301)
    )
    subprocess.run(["git", "fast-import", "--quiet"], input=history, text=True, check=True)
    commits = ci.git("rev-list", "--reverse", "topic").splitlines()
    assert len(commits) == 301
    head = commits[-1]
    assert ci.revisions(head, "") == [head]
    groups = ci.batches(ci.revisions(head, commits[0]))
    assert len(groups) <= 256
    assert sorted(sha for batch in groups for sha in batch) == sorted(commits[1:])
    assert ci.revisions(head, commits[-3]) == commits[-2:]
    replacement = ci.git(
        "-c",
        "user.name=Fixture",
        "-c",
        "user.email=fixture@example.invalid",
        "commit-tree",
        "topic^{tree}",
        "-p",
        commits[-3],
        "-m",
        "Rebased topic",
    )
    ci.git("update-ref", "refs/heads/topic", replacement, head)
    assert ci.revisions(ci.git("rev-parse", "topic"), commits[-3]) == [replacement]
    with pytest.raises(ValueError, match="no commits"):
        ci.revisions(head, head)


def test_bad_early_commit_cannot_hide_behind_clean_tip(
    git_checkout: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(git_checkout)
    # Each revision must see its own committed file and no previous build outputs.
    command = (
        sys.executable,
        "-c",
        "from pathlib import Path; Path('built').touch(exist_ok=False); "
        "assert Path('status').read_text() == 'good'",
    )
    monkeypatch.setattr(ci, "CHECKS", (command,))
    shas = []
    for status in ("bad", "good"):
        Path("status").write_text(status)
        ci.git("add", "--", "status")
        ci.git(
            "-c",
            "user.name=Fixture",
            "-c",
            "user.email=fixture@example.invalid",
            "commit",
            "-qm",
            status,
        )
        shas.append(ci.git("rev-parse", "HEAD"))
    directory = git_checkout / "reports"
    directory.mkdir()
    report = directory / "revisions-0.json"
    assert not ci.check_batch(shas, report)
    assert json.loads(report.read_text()) == [[shas[0], "failed"], [shas[1], "passed"]]
    with pytest.raises(ValueError, match="Batch 0"):
        ci.verify([shas], directory)


def test_aggregate_rejects_missing_duplicate_and_skipped_results(tmp_path: Path) -> None:
    groups = [["a" * 40, "b" * 40]]
    passed = [[sha, "passed"] for sha in groups[0]]
    with pytest.raises(ValueError, match="Missing"):
        ci.verify(groups, tmp_path)
    report = tmp_path / "revisions-0.json"
    for invalid in (passed[1:], passed * 2, [passed[0], [groups[0][1], "skipped"]]):
        report.write_text(json.dumps(invalid))
        with pytest.raises(ValueError, match="Batch 0"):
            ci.verify(groups, tmp_path)
    report.write_text(json.dumps(passed))
    ci.verify(groups, tmp_path)
