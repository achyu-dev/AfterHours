"""Exercise the real hooks in a small repository without invoking this suite recursively."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PRE_COMMIT = ("uv", "run", "--frozen", "pre-commit")
COMMIT = (
    "git",
    "-c",
    "user.name=Fixture",
    "-c",
    "user.email=fixture@example.invalid",
    "commit",
    "-m",
    "Check fixture",
)


def run(repo: Path, *args: str, fails: bool = False) -> str:
    result = subprocess.run(
        args, cwd=repo, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60
    )
    assert (result.returncode != 0) == fails, result.stdout
    return result.stdout


@pytest.fixture
def project(git_checkout: Path) -> Path:
    repo = git_checkout
    # The copied type checker configuration resolves CI imports from this directory.
    (repo / ".github/scripts").mkdir(parents=True)
    for name in (".pre-commit-config.yaml", "pyproject.toml", "uv.lock", "scripts/run_tests.py"):
        (repo / name).parent.mkdir(exist_ok=True)
        shutil.copyfile(ROOT / name, repo / name)

    # Record web script dispatch without installing another Next.js tree. Keep the
    # real combined runner and give it only a tiny Python suite in this checkout.
    scripts = {key: f"node record.cjs {key}" for key in ("lint", "typecheck", "format:check")}
    scripts["test"] = json.loads((ROOT / "package.json").read_text())["scripts"]["test"]
    (repo / "record.cjs").write_text(
        'require("node:fs").appendFileSync("checks.log", process.argv[2] + "\\n");\n'
    )
    (repo / "package.json").write_text(json.dumps({"name": "fixture", "scripts": scripts}) + "\n")
    (repo / "package-lock.json").write_text(
        '{"name":"fixture","lockfileVersion":3,"packages":{"":{"name":"fixture"}}}\n'
    )
    (repo / "tests/unit").mkdir(parents=True)
    (repo / "tests/unit/test_guide.py").write_text(
        "from pathlib import Path\n\n\ndef test_setup_instructions() -> None:\n"
        '    with Path("checks.log").open("a") as log:\n'
        '        log.write("pytest\\n")\n'
        '    assert "npm ci" in Path("guide.md").read_text()\n'
    )
    (repo / "guide.md").write_text("Run `npm ci`.\n")
    run(
        repo,
        "git",
        "add",
        "--",
        ".pre-commit-config.yaml",
        "pyproject.toml",
        "uv.lock",
        "scripts/run_tests.py",
        "record.cjs",
        "package.json",
        "package-lock.json",
        "tests/unit/test_guide.py",
        "guide.md",
    )
    return repo


def test_docs_only_commit_blocks_on_failed_test_then_runs_once_after_fix(project: Path) -> None:
    run(project, *COMMIT)
    base = run(project, "git", "rev-parse", "HEAD")
    run(project, *PRE_COMMIT, "install")
    guide = project / "guide.md"
    guide.write_text("Install the packages.\n")
    run(project, "git", "add", "--", "guide.md")
    output = run(project, *COMMIT, fails=True)
    assert "test_setup_instructions" in output
    assert run(project, "git", "rev-parse", "HEAD") == base

    guide.write_text("Install packages with `npm ci`.\n")
    run(project, "git", "add", "--", "guide.md")
    run(project, *COMMIT)
    assert run(project, "git", "diff", "--name-only", "HEAD^", "HEAD") == "guide.md\n"
    assert (project / "checks.log").read_text().splitlines() == [
        "lint",
        "typecheck",
        "format:check",
        "pytest",
    ] * 2


def test_clean_checkout_finds_stale_locks_and_bad_files_preserving_metadata(project: Path) -> None:
    header = '---\nname: "Guide"\ndescription: Review setup\ntools: [read, search]\n---\n'
    agent = project / "guide.md"
    agent.write_text(header + "\n##    Instructions\n\nRun `npm ci`.\n")
    (project / "bad.yaml").write_text("items: [\n")
    (project / "bad.toml").write_text("items = [\n")
    (project / "debug.py").write_text("breakpoint()\n")
    (project / "missing-link").symlink_to("absent")
    (project / "large.bin").write_bytes(bytes(501 * 1024))
    (project / "notes.txt").write_bytes(b"extra  \nend")

    # Change local metadata so neither lock check requires a registry lookup.
    manifest = project / "package.json"
    manifest.write_text(
        json.dumps({**json.loads(manifest.read_text()), "workspaces": ["extra"]}) + "\n"
    )
    (project / "extra").mkdir()
    (project / "extra/package.json").write_text('{"name":"extra","version":"1.0.0"}\n')
    python = project / "pyproject.toml"
    python.write_text(python.read_text().replace("dev = [", 'dev = [\n    "identify",'))
    run(
        project,
        "git",
        "add",
        "--",
        "guide.md",
        "bad.yaml",
        "bad.toml",
        "debug.py",
        "missing-link",
        "large.bin",
        "notes.txt",
        "package.json",
        "extra/package.json",
        "pyproject.toml",
    )
    run(project, *COMMIT)
    assert run(project, "git", "status", "--porcelain") == ""

    output = run(project, *PRE_COMMIT, "run", "--all-files", fails=True)
    for hook in (
        "uv-lock",
        "npm-lock",
        "check-yaml",
        "check-toml",
        "check-symlinks",
        "check-added-large-files",
        "debug-statements",
        "mdformat",
        "trailing-whitespace",
        "end-of-file-fixer",
    ):
        assert f"- hook id: {hook}\n" in output, output
    assert agent.read_text() == header + "\n## Instructions\n\nRun `npm ci`.\n"
    assert (project / "notes.txt").read_bytes() == b"extra\nend\n"
    run(project, "git", "diff", "--exit-code", "--", "uv.lock", "package-lock.json")
