"""Exercise the repository's path rules without opening any private files."""

import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PRIVATE = (
    ".env",
    ".env.local",
    "worker.env",
    "USER.md",
    "USER.md.bak",
    "credentials.json",
    "client_secret_demo.json",
    "tokens.txt",
    "tokens.json",
    "secrets/key",
    "private/notes",
    "runtime/inbox",
    "calendar.ics",
    "calendar.json",
    "calendars/event.json",
    "plans.db",
    "plans.sqlite3-wal",
    "plans.sqlite3.bak",
    "logs/worker",
    "worker.log.1",
    "transcripts/session.txt",
    "transcripts.jsonl",
    "recordings/voice.wav",
    "weights/model.bin",
    "model.bin",
    "local.gguf",
    "ggml-small.bin",
    "model.safetensors",
    ".venv/bin/python",
    ".cache/model",
    "__pycache__/test.pyc",
    "node_modules/library/index.js",
    ".next/cache/item",
)
BLOCKED = {prefix + path for path in PRIVATE for prefix in ("", "nested/")}
BLOCKED.add("nested/.env.example")
PUBLIC = {".env.example", "USER.example.md", "backend/calendar.py", "frontend/app/page.tsx"}


def git_paths(*args: str) -> list[str]:
    """Pass only synthetic path names to Git, independent of global ignore rules."""
    result = subprocess.run(
        ["git", "-c", "core.excludesFile=/dev/null", *args, "--stdin"],
        cwd=ROOT,
        input="".join(f"{path}\n" for path in sorted(BLOCKED | PUBLIC)),
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.splitlines()


class PrivatePathsTest(unittest.TestCase):
    def test_git_ignores_private_paths_but_accepts_public_examples(self) -> None:
        ignored = git_paths("check-ignore", "--no-index")
        self.assertSetEqual(set(ignored), BLOCKED)

    def test_archive_excludes_even_previously_tracked_private_paths(self) -> None:
        attributes = git_paths("check-attr", "export-ignore")
        excluded = {line.split(":", 1)[0] for line in attributes if line.endswith(": set")}
        self.assertSetEqual(excluded, BLOCKED)
