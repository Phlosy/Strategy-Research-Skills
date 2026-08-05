#!/usr/bin/env python3
"""Propose Closure for an Idea; only the Skill may propose, user must confirm."""

from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

import sr_state
import transition_idea


ALLOWED = {"frozen", "no_edge", "insufficient_evidence", "exhausted", "stopped_by_user"}


def propose(project_root, idea_id: str, result: str, reason: str, evidence: list[str]) -> dict:
    if result not in ALLOWED:
        raise ValueError(f"closure result 必须是 {sorted(ALLOWED)}")
    case = sr_state.load_case(project_root, idea_id)
    sr_state.assert_writable(case)
    lifecycle = case.setdefault("lifecycle", {})
    lifecycle["closure_result"] = result
    lifecycle["closure_reason"] = reason
    lifecycle["closure_evidence_ids"] = evidence or []
    lifecycle["closure_pending"] = {"pending_work": case.get("current_conclusion"), "unfinished": []}
    sr_state.write_case(project_root, idea_id, case)
    transition_idea.transition(project_root, idea_id, "closure_proposed", reason)
    return {"idea_id": idea_id, "closure_result": result, "status": "closure_proposed"}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", default=None)
    parser.add_argument("--idea", required=True)
    parser.add_argument("--result", required=True)
    parser.add_argument("--reason", required=True)
    parser.add_argument("--evidence", default="", help="逗号分隔的 EV ID")
    args = parser.parse_args(argv)
    root = Path(args.project or Path.cwd()).resolve()
    try:
        result = propose(root, args.idea, args.result, args.reason, [e.strip() for e in args.evidence.split(",") if e.strip()])
    except (ValueError, PermissionError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(f"OK: {result['idea_id']} -> closure_proposed ({result['closure_result']})，等待用户确认")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
