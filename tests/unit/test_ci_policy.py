"""Exercise the actual first step of the workflow without Git or a network."""

import subprocess
from pathlib import Path

import pytest
import yaml

WORKFLOW = Path(__file__).resolve().parents[2] / ".github/workflows/ci_checks.yml"
GATE = yaml.safe_load(WORKFLOW.read_text())["jobs"]["plan"]["steps"][0]["run"]
REPO = "example/afterhours"


@pytest.mark.parametrize(
    ("source", "branch", "target", "rejection"),
    [
        (REPO, "feature", "dev", ""),
        (REPO, "feature", "main", ""),
        (REPO, "dev", "main", ""),
        ("fork/afterhours", "dev", "main", "source"),
        (None, "feature", "dev", "source"),
        (REPO, "feature", "release", "target"),
        (REPO, "feature", "Dev", "target"),
    ],
)
def test_pr_policy(source: str | None, branch: str, target: str, rejection: str) -> None:
    result = subprocess.run(
        ["bash", "-eu", "-c", GATE],
        env={
            "GITHUB_EVENT_NAME": "pull_request",
            "GITHUB_REPOSITORY": REPO,
            "GITHUB_HEAD_REF": branch,
            "SOURCE_REPO": source or "",
            "TARGET": target,
            "BASE_SHA": "a" * 40,
            "HEAD_SHA": "b" * 40,
        },
        capture_output=True,
        text=True,
    )
    if rejection:
        assert result.returncode != 0
        assert "::error::" in result.stdout and rejection in result.stdout
    else:
        assert result.returncode == 0, result.stderr
