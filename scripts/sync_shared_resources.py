#!/usr/bin/env python3
"""Synchronize canonical shared resources into independently installable Skills."""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path


SKILLS = ("sr-create", "sr-research", "sr-experiment", "sr-freeze")
SHARED_FILES = (
    "references/evidence-source-protocol.md",
    "references/failure-pivot-protocol.md",
    "references/handoff-recommendation.md",
    "references/language-policy.md",
    "references/lifecycle-gates.md",
    "references/output-paths.md",
    "references/role-source-manifest.json",
    "references/role-roster.md",
    "references/strategy-case-contract.md",
    "assets/evidence-ledger-template.jsonl",
    "assets/strategy-case-template.md",
    "scripts/prepare_role_input.py",
    "scripts/validate_pivot_proposal.py",
    "scripts/validate_role_opinions.py",
    "scripts/validate_gates.py",
    "scripts/validate_handoff.py",
    "scripts/validate_evidence_ledger.py",
)
DEFAULT_MANIFEST = {relative: list(SKILLS) for relative in SHARED_FILES}


def collect_drift(root, manifest=None):
    root = Path(root)
    manifest = DEFAULT_MANIFEST if manifest is None else manifest
    drift = []
    for relative, skills in manifest.items():
        source = root / "shared" / relative
        if not source.is_file():
            drift.append(f"missing canonical resource: {source.relative_to(root)}")
            continue
        canonical = source.read_bytes()
        for skill in skills:
            destination = root / "skills" / skill / relative
            if not destination.is_file():
                drift.append(f"missing copy: {destination.relative_to(root)}")
            elif destination.read_bytes() != canonical:
                drift.append(f"stale copy: {destination.relative_to(root)}")
    return drift


def synchronize(root, manifest=None):
    root = Path(root)
    manifest = DEFAULT_MANIFEST if manifest is None else manifest
    copied = []
    for relative, skills in manifest.items():
        source = root / "shared" / relative
        if not source.is_file():
            raise FileNotFoundError(f"missing canonical resource: {source}")
        canonical = source.read_bytes()
        for skill in skills:
            destination = root / "skills" / skill / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            if not destination.is_file() or destination.read_bytes() != canonical:
                shutil.copyfile(source, destination)
                copied.append(destination.relative_to(root).as_posix())
    return copied


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Report drift without writing files")
    args = parser.parse_args(argv)
    root = Path(__file__).resolve().parents[1]
    if args.check:
        drift = collect_drift(root)
        if drift:
            for item in drift:
                print(f"ERROR: {item}", file=sys.stderr)
            return 1
        print("OK: shared resources are synchronized")
        return 0
    copied = synchronize(root)
    print(f"OK: synchronized {len(copied)} resource copies")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
