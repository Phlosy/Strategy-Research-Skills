#!/usr/bin/env python3
"""Run repository parity, unit tests, and Skill Creator structural validation."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path


SKILLS = ("sr-create", "sr-research", "sr-experiment", "sr-freeze")


def run(command, cwd):
    print("+", " ".join(str(part) for part in command), flush=True)
    return subprocess.run(command, cwd=cwd, check=False).returncode


def find_quick_validate():
    candidates = []
    if os.environ.get("CODEX_HOME"):
        candidates.append(
            Path(os.environ["CODEX_HOME"])
            / "skills/.system/skill-creator/scripts/quick_validate.py"
        )
    candidates.extend(
        [
            Path.home() / ".codex/skills/.system/skill-creator/scripts/quick_validate.py",
        ]
    )
    return next((candidate for candidate in candidates if candidate.is_file()), None)


def main():
    root = Path(__file__).resolve().parents[1]
    commands = [
        [sys.executable, "scripts/sync_shared_resources.py", "--check"],
        [
            sys.executable,
            "shared/scripts/validate_evidence_ledger.py",
            "shared/assets/evidence-ledger-template.jsonl",
        ],
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py"],
    ]
    npm = shutil.which("npm")
    if npm is None:
        print("ERROR: npm is required to validate the cross-agent installer", file=sys.stderr)
        return 1
    commands.append([npm, "test"])
    for command in commands:
        if run(command, root):
            return 1
    validator = find_quick_validate()
    if validator is None:
        print("ERROR: Skill Creator quick_validate.py was not found", file=sys.stderr)
        return 1
    for skill in SKILLS:
        if run([sys.executable, str(validator), str(root / "skills" / skill)], root):
            return 1
    print("OK: validation suite passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
