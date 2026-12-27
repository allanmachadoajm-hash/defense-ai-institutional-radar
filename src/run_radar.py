#!/usr/bin/env python3
"""Unified entrypoint for the EU & FR Defense/AI Institutional Tender Radar."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent


def main() -> int:
    for script in ("pipeline.py", "build_site.py"):
        print(f"=== Running {script} ===", flush=True)
        proc = subprocess.run([sys.executable, str(SRC_DIR / script)], cwd=str(SRC_DIR.parent))
        if proc.returncode != 0:
            return proc.returncode
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
