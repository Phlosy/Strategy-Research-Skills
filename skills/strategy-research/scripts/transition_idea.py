#!/usr/bin/env python3
"""Unified lifecycle transition for an Idea, with write protection and audit log."""

from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

import sr_project
import sr_state
from sr_yaml import parse_yaml


def load_machine() -> dict:
    path = Path(__file__).resolve().parents[1] / "references" / "lifecycle-state-machine.yaml"
    return parse_yaml(path.read_text(encoding="utf-8"))


def transition(project_root, idea_id: str, to: str, reason: str | None = None) -> dict:
    machine = load_machine()
    case = sr_state.load_case(project_root, idea_id)
    current = (case.get("lifecycle") or {}).get("status")
    allowed = machine["transitions"].get(current, [])
    if to not in allowed:
        raise ValueError(f"非法生命周期迁移 {current} -> {to}")
    if to == "closed":
        if not case.get("lifecycle", {}).get("closure_proposed_at"):
            raise ValueError("closed 必须先经过 propose_closure 提出 closure_proposed")
        if not case.get("lifecycle", {}).get("closure_result"):
            raise ValueError("closed 必须携带 closure_result")
    if to == "closure_proposed":
        if not case.get("lifecycle", {}).get("closure_reason"):
            raise ValueError("closure_proposed 必须携带 closure_reason/closure_result/evidence_ids")
    lifecycle = case.setdefault("lifecycle", {})
    previous_hash = case.get("case_hash")
    lifecycle["status"] = to
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if to in ("paused", "blocked"):
        lifecycle["closure_proposed_at"] = None
    if to == "closure_proposed":
        lifecycle["closure_proposed_at"] = now
    if to == "closed":
        lifecycle["closed_at"] = now
    if reason:
        lifecycle["transition_reason"] = reason
    case["updated_at"] = now
    new_hash = sr_state.write_case(project_root, idea_id, case, force=to in ("closed", "superseded"))
    sr_state.append_activity(
        project_root, idea_id, "lifecycle_transition", f"{current} -> {to}",
        related=[reason] if reason else None,
        previous_hash=previous_hash, new_hash=new_hash,
    )
    sr_state.sync_and_render(project_root)
    return {"idea_id": idea_id, "from": current, "to": to, "case_hash": new_hash}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", default=None)
    parser.add_argument("--idea", required=True)
    parser.add_argument("--to", required=True)
    parser.add_argument("--reason", default=None)
    args = parser.parse_args(argv)
    root = Path(args.project or Path.cwd()).resolve()
    try:
        result = transition(root, args.idea, args.to, args.reason)
    except (ValueError, PermissionError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(f"OK: {result['idea_id']} {result['from']} -> {result['to']} (case_hash={result['case_hash'][:12]})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
