#!/usr/bin/env python3
"""User confirmation of a Closure Proposal; only then the Idea becomes closed."""

from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

import sr_state
import transition_idea


def confirm(project_root, idea_id: str, confirmed_by: str = "user") -> dict:
    case = sr_state.load_case(project_root, idea_id)
    if (case.get("lifecycle") or {}).get("status") != "closure_proposed":
        raise ValueError("只有 closure_proposed 状态可以被用户确认关闭")
    case["lifecycle"]["confirmed_by"] = confirmed_by
    case["lifecycle"]["confirmed_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    sr_state.write_case(project_root, idea_id, case)
    transition_idea.transition(project_root, idea_id, "closed")
    case = sr_state.load_case(project_root, idea_id)
    sr_state.append_activity(project_root, idea_id, "closure_confirmed", f"{idea_id} 用户确认关闭")
    sr_state.sync_and_render(project_root)
    return {"idea_id": idea_id, "status": "closed", "closure_result": case["lifecycle"]["closure_result"]}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", default=None)
    parser.add_argument("--idea", required=True)
    args = parser.parse_args(argv)
    root = Path(args.project or Path.cwd()).resolve()
    try:
        result = confirm(root, args.idea)
    except (ValueError, PermissionError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(f"OK: {result['idea_id']} -> closed ({result['closure_result']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
