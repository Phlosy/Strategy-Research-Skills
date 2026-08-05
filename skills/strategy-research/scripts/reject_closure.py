#!/usr/bin/env python3
"""User rejects a Closure Proposal; Idea returns to active/Discussion."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import sr_state
import transition_idea


def reject(project_root, idea_id: str, reason: str) -> dict:
    case = sr_state.load_case(project_root, idea_id)
    if (case.get("lifecycle") or {}).get("status") != "closure_proposed":
        raise ValueError("只有 closure_proposed 状态可以被拒绝")
    case["lifecycle"]["closure_rejected_reason"] = reason
    case["lifecycle"]["closure_result"] = None
    case["lifecycle"]["closure_reason"] = None
    case["lifecycle"]["closure_proposed_at"] = None
    sr_state.write_case(project_root, idea_id, case)
    transition_idea.transition(project_root, idea_id, "active", reason)
    sr_state.append_activity(project_root, idea_id, "closure_rejected", reason)
    sr_state.sync_and_render(project_root)
    return {"idea_id": idea_id, "status": "active"}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", default=None)
    parser.add_argument("--idea", required=True)
    parser.add_argument("--reason", required=True)
    args = parser.parse_args(argv)
    root = Path(args.project or Path.cwd()).resolve()
    try:
        result = reject(root, args.idea, args.reason)
    except (ValueError, PermissionError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(f"OK: {result['idea_id']} 返回 active")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
