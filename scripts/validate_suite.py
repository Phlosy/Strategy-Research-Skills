#!/usr/bin/env python3
"""Run repository parity, unit tests, and Skill Creator structural validation."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


SKILLS = ("sr-create", "sr-research", "sr-experiment", "sr-freeze", "strategy-research")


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
        [
            sys.executable,
            "shared/scripts/validate_gates.py",
            "preregistration",
            "tests/fixtures/gate-valid-prereg.md",
        ],
        [
            sys.executable,
            "shared/scripts/validate_gates.py",
            "report",
            "tests/fixtures/gate-valid-report.md",
        ],
        [
            sys.executable,
            "shared/scripts/validate_handoff.py",
            "tests/fixtures/handoff-parent.md",
            "tests/fixtures/handoff-child-ok.md",
        ],
        [
            sys.executable,
            "shared/scripts/validate_role_opinions.py",
            "tests/fixtures/role-discussion-valid.md",
            "tests/fixtures/role-ledger.jsonl",
        ],
        [
            sys.executable,
            "shared/scripts/validate_pivot_proposal.py",
            "tests/fixtures/pivot-proposal-valid.md",
            "tests/fixtures/pivot-case.md",
            "tests/fixtures/role-ledger.jsonl",
        ],
        [
            sys.executable,
            "shared/scripts/validate_pivot_proposal.py",
            "tests/fixtures/pivot-proposal-same-family.md",
            "tests/fixtures/pivot-case.md",
            "tests/fixtures/role-ledger.jsonl",
        ],
        [
            sys.executable,
            "skills/strategy-research/scripts/validate_work_order.py",
            "tests/fixtures/sr-work-order-valid.yaml",
        ],
        [
            sys.executable,
            "skills/strategy-research/scripts/validate_freeze_contract.py",
            "tests/fixtures/sr-freeze-contract-valid.yaml",
        ],
        [
            sys.executable,
            "skills/strategy-research/scripts/validate_gate.py",
            "work",
            "tests/fixtures/sr-work-order-valid.yaml",
        ],
        [
            sys.executable,
            "skills/strategy-research/scripts/validate_role_artifacts.py",
            "tests/fixtures/roles/mechanism-map-valid.json",
            "--role",
            "mechanism_analyst",
        ],
        [sys.executable, "skills/strategy-research/scripts/load_market_pack.py", "--market", "crypto"],
        [
            sys.executable,
            "skills/strategy-research/scripts/validate_market_pack.py",
            "--market",
            "crypto",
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
    with tempfile.TemporaryDirectory() as tmp:
        prepare = [
            sys.executable,
            "shared/scripts/prepare_role_input.py",
            "--case",
            "tests/fixtures/handoff-parent.md",
            "--ledger",
            "tests/fixtures/role-ledger.jsonl",
            "--out",
            tmp,
            "--roles",
            "Quinn,Nora",
        ]
        if run(prepare, root):
            return 1
        for name in ("Quinn", "Nora"):
            if not (Path(tmp) / name / "input.md").is_file():
                print(f"ERROR: missing role input pack for {name}", file=sys.stderr)
                return 1
    negative = [
        [
            sys.executable,
            "shared/scripts/validate_gates.py",
            "preregistration",
            "tests/fixtures/gate-invalid-prereg.md",
        ],
        [
            sys.executable,
            "shared/scripts/validate_gates.py",
            "report",
            "tests/fixtures/gate-invalid-report.md",
        ],
        [
            sys.executable,
            "shared/scripts/validate_handoff.py",
            "tests/fixtures/handoff-parent.md",
            "tests/fixtures/handoff-child-missing.md",
        ],
        [
            sys.executable,
            "shared/scripts/validate_role_opinions.py",
            "tests/fixtures/role-discussion-invalid.md",
            "tests/fixtures/role-ledger.jsonl",
        ],
        [
            sys.executable,
            "shared/scripts/validate_pivot_proposal.py",
            "tests/fixtures/pivot-proposal-no-evidence.md",
            "tests/fixtures/pivot-case.md",
            "tests/fixtures/role-ledger.jsonl",
        ],
        [
            sys.executable,
            "shared/scripts/validate_pivot_proposal.py",
            "tests/fixtures/pivot-proposal-deadend.md",
            "tests/fixtures/pivot-case-deadend.md",
            "tests/fixtures/role-ledger.jsonl",
        ],
        [
            sys.executable,
            "skills/strategy-research/scripts/validate_work_order.py",
            "tests/fixtures/sr-work-order-multi-change.yaml",
        ],
        [
            sys.executable,
            "skills/strategy-research/scripts/validate_freeze_contract.py",
            "tests/fixtures/sr-freeze-contract-invalid.yaml",
        ],
        [
            sys.executable,
            "skills/strategy-research/scripts/validate_gate.py",
            "research",
            "tests/fixtures/sr-research-task-unconfirmed.yaml",
        ],
        [
            sys.executable,
            "skills/strategy-research/scripts/validate_role_artifacts.py",
            "tests/fixtures/roles/mechanism-map-generic.json",
            "--role",
            "mechanism_analyst",
        ],
        [
            sys.executable,
            "skills/strategy-research/scripts/data/discover.py",
            "--provider",
            "nonexistent",
            "--market",
            "crypto",
        ],
    ]
    for command in negative:
        if run(command, root) == 0:
            print("ERROR: negative gate fixture unexpectedly passed", file=sys.stderr)
            return 1
    validator = find_quick_validate()
    if validator is None:
        print("ERROR: Skill Creator quick_validate.py was not found", file=sys.stderr)
        return 1
    try:
        import yaml  # noqa: F401
    except ModuleNotFoundError:
        print(
            "WARN: PyYAML 不可用，跳过外部 quick_validate（frontmatter 契约由 "
            "tests/test_skill_contracts.py 覆盖）。安装 requirements-dev.txt 可启用。",
            file=sys.stderr,
        )
    else:
        for skill in SKILLS:
            if run([sys.executable, str(validator), str(root / "skills" / skill)], root):
                return 1
    print("OK: validation suite passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
