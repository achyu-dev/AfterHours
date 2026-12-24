"""Catch test files that normal runner globs would silently skip."""

import subprocess
import sys
from pathlib import Path

import pytest

RUNNER = Path(__file__).resolve().parents[2] / "scripts/run_tests.py"


def test_misplaced_files_block_collection_before_execution(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # A parent Git hook can otherwise point the fixture at the contributor's index.
    for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR"):
        monkeypatch.delenv(name, raising=False)
    subprocess.run(["git", "init", "--quiet"], cwd=tmp_path, check=True)
    misplaced = (
        "frontend/app/page.test.tsx",
        "backend/test_health.py",
        "tests/unit/journey.spec.ts",
        "tests/other/test_worker.py",
    )
    for name in misplaced:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
    # Exercise both the index and untracked files, even in a single-category run.
    subprocess.run(["git", "add", "--", misplaced[0]], cwd=tmp_path, check=True)
    result = subprocess.run(
        [sys.executable, str(RUNNER), "unit", "--list"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
    )

    assert result.returncode != 0
    for name in misplaced:
        assert str(Path(name)) in result.stderr.splitlines()
