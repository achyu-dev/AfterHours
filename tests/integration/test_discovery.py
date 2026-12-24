"""Catch test files that normal runner globs would silently skip."""

import subprocess
import sys
from pathlib import Path

RUNNER = Path(__file__).resolve().parents[2] / "scripts/run_tests.py"


def test_misplaced_files_block_collection_before_execution(git_checkout: Path) -> None:
    misplaced = (
        "frontend/app/page.test.tsx",
        "backend/test_health.py",
        "tests/unit/journey.spec.ts",
        "tests/other/test_worker.py",
    )
    for name in misplaced:
        path = git_checkout / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
    # Exercise both the index and untracked files, even in a single-category run.
    subprocess.run(["git", "add", "--", misplaced[0]], cwd=git_checkout, check=True)
    result = subprocess.run(
        [sys.executable, str(RUNNER), "unit", "--list"],
        cwd=git_checkout,
        capture_output=True,
        text=True,
    )

    assert result.returncode != 0
    for name in misplaced:
        assert str(Path(name)) in result.stderr.splitlines()
