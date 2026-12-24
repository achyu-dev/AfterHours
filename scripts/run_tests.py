"""Validate test placement, then run or list the selected category from the repo root."""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

CATEGORIES = ("unit", "functional", "integration")
RUNNERS = {
    "pytest": [sys.executable, "-m", "pytest"],
    "vitest": ["vitest"],
    "playwright": ["playwright", "test"],
}
SOURCE = ("py", "js", "jsx", "ts", "tsx", "cjs", "mjs", "cts", "mts")


def owner(path: Path) -> str | None:
    """Identify test files by convention. Only support modules may live outside a category."""
    parts = path.parts
    python = path.match("test_*.py") or path.match("*_test.py")
    browser = path.name.endswith(".spec.ts")
    frontend = path.name.endswith((".test.ts", ".test.tsx"))
    if "__tests__" in parts or "tests" in parts[1:-1]:
        raise ValueError(path)
    if parts[0] == "tests" and len(parts) >= 3 and parts[1] in CATEGORIES:
        if python:
            return "pytest"
        if browser and parts[1] == "functional":
            return "playwright"
        if frontend and parts[1] in ("unit", "integration"):
            return "vitest"
        if path.name in ("conftest.py", "__init__.py"):
            return None
        raise ValueError(path)

    if path.stem == "tests" or re.search(
        r"(^|[._-])(test|spec)([._-]|$)", path.stem, re.IGNORECASE
    ):
        raise ValueError(path)
    if parts[0] == "tests" and parts[1] != "support" and path.name != "conftest.py":
        raise ValueError(path)
    return None


def inventory() -> dict[Path, str]:
    # Include new files before staging. Git excludes ignored caches and private directories.
    paths = subprocess.check_output(
        [
            "git",
            "ls-files",
            "-z",
            "--cached",
            "--others",
            "--exclude-standard",
            "--",
            *(f"*.{ext}" for ext in SOURCE),
        ],
        text=True,
    )
    files = {}
    errors = []
    for path in map(Path, paths.split("\0")):
        if not path.is_file():
            continue
        try:
            if runner := owner(path):
                files[path] = runner
        except ValueError:
            errors.append(str(path))
    if errors:
        raise SystemExit(
            "Misplaced or unsupported test files (see README.md):\n" + "\n".join(errors)
        )
    return files


def collect(runner: str, scope: list[str]) -> list[tuple[Path, str]]:
    """Use native collection so parameterized cases have their own names."""
    command = RUNNERS[runner]
    if runner == "pytest":
        output = subprocess.check_output([*command, "--collect-only", "-q", *scope], text=True)
        return [
            (Path(file), name)
            for file, sep, name in (line.partition("::") for line in output.splitlines())
            if sep
        ]
    if runner == "vitest":
        output = subprocess.check_output(
            [*command, "list", "--json", "--no-static-parse", *scope], text=True
        )
        return [
            (Path(case["file"]).relative_to(Path.cwd()), case["name"])
            for case in json.loads(output)
        ]
    output = subprocess.check_output([*command, "--list", "--reporter=json"], text=True)
    report = json.loads(output)
    root = Path(report["config"]["rootDir"]).relative_to(Path.cwd())
    suites = [(suite, "") for suite in report["suites"]]
    cases = []
    while suites:
        suite, prefix = suites.pop()
        for child in suite.get("suites", []):
            suites.append((child, prefix + child["title"] + " > "))
        for spec in suite["specs"]:
            cases.extend((root / spec["file"], prefix + spec["title"]) for _ in spec["tests"])
    return sorted(cases)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("category", nargs="?", choices=CATEGORIES)
    parser.add_argument("--list", action="store_true", help="check and print the collection")
    args = parser.parse_args()
    files = {
        p: r for p, r in inventory().items() if not args.category or p.parts[1] == args.category
    }
    if not files:
        raise SystemExit("No tests found for this selection")
    for runner, command in RUNNERS.items():
        expected = {p for p, r in files.items() if r == runner}
        if not expected:
            continue
        scope = [f"tests/{args.category}/"] if args.category and runner != "playwright" else []
        if args.list:
            cases = collect(runner, scope)
            mismatch = expected.symmetric_difference(file for file, _ in cases)
            if mismatch:
                raise SystemExit(
                    f"{runner}: collection differs for {', '.join(map(str, mismatch))}"
                )
            seen = set()
            for path, name in cases:
                if (path, name) in seen:
                    raise SystemExit(f"{runner}: duplicate test {path}::{name}")
                seen.add((path, name))
                print(f"{runner} {path.as_posix()}::{name}")
        else:
            mode = ["run"] if runner == "vitest" else []
            subprocess.run([*command, *mode, *scope], check=True)


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        if error.stdout:
            print("Collection failed. Run npm test for runner diagnostics.", file=sys.stderr)
        sys.exit(error.returncode)
