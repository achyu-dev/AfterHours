"""Playwright's isolated demo uses a disposable store and the test web origin."""

import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import uvicorn

from backend.clock import SystemClock
from backend.demo import create_demo
from backend.storage import Database

if __name__ == "__main__":
    with TemporaryDirectory() as root:
        app = create_demo(
            Database(Path(root), "demo"),
            SystemClock(),
            origin="http://127.0.0.1:3105",
            profile_path=Path(sys.argv[1]) if len(sys.argv) > 1 else None,
        )
        uvicorn.run(app, host="127.0.0.1", port=8000, access_log=False, proxy_headers=False)
