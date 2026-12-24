"""Plan, run and verify immutable revisions for the read-only Actions workflow."""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

# Pass only batch numbers through Actions outputs, even for very large PRs.
MAX_BATCHES = 32
CHECKS = (
    ("uv", "lock", "--check"),
    ("uv", "sync", "--locked"),
    ("npm", "ci", "--no-audit", "--no-fund"),
    ("npm", "exec", "--", "playwright", "install", "chromium", "--only-shell"),
    ("uv", "run", "--frozen", "pre-commit", "run", "--all-files", "--show-diff-on-failure"),
    ("npm", "run", "build"),
)


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], text=True).strip()


def revisions(head: str, base: str) -> list[str]:
    """An empty base denotes a branch push. A PR uses its event's base and head."""
    for sha in (head, base) if base else (head,):
        if not re.fullmatch("[0-9a-f]{40}", sha) or git("cat-file", "-t", sha) != "commit":
            raise ValueError(f"Expected a full commit SHA, got {sha!r}")
    if not base:
        return [head]
    if git("rev-parse", "--is-shallow-repository") != "false":
        raise ValueError("PR checks require complete Git history")
    commits = git("rev-list", "--reverse", "--topo-order", f"{base}..{head}").splitlines()
    if not commits:
        raise ValueError("The PR introduces no commits")
    return commits


def batches(commits: list[str]) -> list[list[str]]:
    count = min(len(commits), MAX_BATCHES)
    return [commits[i::count] for i in range(count)]


def check_revision(sha: str) -> None:
    # No index, dependency tree or generated build output survives into the next SHA.
    with TemporaryDirectory(prefix="revision-") as directory:
        subprocess.run(
            ["git", "clone", "--quiet", "--no-hardlinks", "--no-checkout", ".", directory],
            check=True,
        )
        subprocess.run(["git", "checkout", "--quiet", "--detach", sha], cwd=directory, check=True)
        for command in CHECKS:
            subprocess.run(command, cwd=directory, check=True)


def check_batch(commits: list[str], report: Path) -> bool:
    results = []
    for sha in commits:
        print(f"::group::Checking {sha}", flush=True)
        try:
            check_revision(sha)
        except (OSError, subprocess.CalledProcessError) as exc:
            print(f"::error::Failed {sha}: {exc}", flush=True)
            status = "failed"
        else:
            status = "passed"
        finally:
            print("::endgroup::", flush=True)
        results.append([sha, status])
        print(f"{sha} {status}", flush=True)
    report.write_text(json.dumps(results) + "\n")
    return all(status == "passed" for _, status in results)


def verify(groups: list[list[str]], directory: Path) -> None:
    expected = {f"revisions-{i}.json" for i in range(len(groups))}
    if {p.name for p in directory.iterdir()} != expected:
        raise ValueError("Missing or unexpected batch reports")
    for i, commits in enumerate(groups):
        actual = json.loads((directory / f"revisions-{i}.json").read_text())
        if actual != [[sha, "passed"] for sha in commits]:
            raise ValueError(f"Batch {i} requires one pass per revision: {', '.join(commits)}")
        for sha in commits:
            print(f"{sha} passed")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("plan", "check", "verify"))
    parser.add_argument("head")
    parser.add_argument("base", help="full PR base SHA, or an empty string for a push")
    parser.add_argument("directory", nargs="?", type=Path)
    parser.add_argument("batch", nargs="?", type=int)
    args = parser.parse_args()
    groups = batches(revisions(args.head, args.base))
    if args.command == "plan":
        print("matrix=" + json.dumps({"batch": list(range(len(groups)))}))
    elif args.directory is None:
        parser.error("A report directory is required")
    elif args.command == "verify":
        verify(groups, args.directory)
    else:
        if args.batch is None or not 0 <= args.batch < len(groups):
            parser.error("Invalid batch number")
        report = args.directory / f"revisions-{args.batch}.json"
        if not check_batch(groups[args.batch], report):
            sys.exit(1)


if __name__ == "__main__":
    main()
