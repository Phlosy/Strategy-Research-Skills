#!/usr/bin/env python3
"""Sync registry.yaml entries from each idea's case.yaml and re-render registry.md."""

from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

import render_registry
import sr_project
from sr_yaml import dump_yaml, parse_yaml


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", default=None)
    parser.add_argument("--render", action="store_true", help="同步后重渲染 registry.md")
    args = parser.parse_args(argv)
    root = Path(args.project or Path.cwd()).resolve()
    registry_path = sr_project.registry_path(root)
    if not registry_path.is_file():
        print("ERROR: Registry 不存在", file=sys.stderr)
        return 1
    registry = parse_yaml(registry_path.read_text(encoding="utf-8"))
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    errors = []
    for entry in registry.get("ideas", []):
        case_path = root / entry["path"] / "case.yaml"
        if not case_path.is_file():
            errors.append(f"{entry.get('idea_id')}: case.yaml 缺失 {case_path}")
            continue
        case = parse_yaml(case_path.read_text(encoding="utf-8"))
        entry["title"] = case.get("title", entry.get("title"))
        entry["summary"] = case.get("summary", entry.get("summary"))
        entry["lifecycle_status"] = case.get("lifecycle", {}).get("status")
        entry["closure_result"] = case.get("lifecycle", {}).get("closure_result")
        entry["maturity"] = case.get("maturity")
        entry["objective"] = case.get("objective", entry.get("objective"))
        entry["expected_target"] = case.get("expected_target", entry.get("expected_target"))
        entry["current_conclusion"] = case.get("current_conclusion")
        entry["current_action"] = case.get("current_action")
        entry["progress"] = case.get("counters", {})
        entry["current_candidate_id"] = (case.get("current_candidate") or {}).get("candidate_id")
        entry["main_open_question"] = case.get("main_open_question")
        entry["next_recommended_action"] = case.get("recommended_next_action")
        entry["blockers"] = case.get("blockers", [])
        entry["case_hash"] = case.get("case_hash")
        entry["updated_at"] = now
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    registry_path.write_text(dump_yaml(registry), encoding="utf-8")
    if args.render:
        render_registry.render(registry_path, root)
    print("OK: Registry 已从各 Idea Case 同步")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
