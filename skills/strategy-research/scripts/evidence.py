#!/usr/bin/env python3
"""Built-in evidence tool: role-guarded append/read of the Idea Evidence Ledger."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import sr_project
import sr_state
import sr_tools


def append(project_root, idea_id: str, role_id: str, record: dict) -> None:
    idea = sr_state.idea_dir(project_root, idea_id)
    sr_tools.guard(role_id, "evidence.append", str(idea / "evidence-ledger.jsonl"), idea)
    case = sr_state.load_case(project_root, idea_id)
    sr_state.assert_writable(case)
    required = {"evidence_id", "evidence_kind", "claim", "status", "sources"}
    if not required.issubset(record):
        raise ValueError(f"证据记录缺少必填字段: {sorted(required - set(record))}")
    record["role"] = role_id if role_id != "research_chair" else record.get("role", "shared")
    ledger = idea / "evidence-ledger.jsonl"
    with ledger.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    sr_state.append_activity(project_root, idea_id, "evidence_appended", f"{record['evidence_id']} by {role_id}")


def read(project_root, idea_id: str, role_id: str) -> list[dict]:
    idea = sr_state.idea_dir(project_root, idea_id)
    sr_tools.guard(role_id, "evidence.read", str(idea / "evidence-ledger.jsonl"), idea)
    records = []
    path = idea / "evidence-ledger.jsonl"
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                records.append(json.loads(line))
    return records


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", default=None)
    parser.add_argument("--idea", required=True)
    parser.add_argument("--role", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("append"); p.add_argument("--record", required=True, help="JSON 字符串")
    sub.add_parser("read")
    args = parser.parse_args(argv)
    root = Path(args.project or Path.cwd()).resolve()
    try:
        if args.command == "append":
            append(root, args.idea, args.role, json.loads(args.record))
            print("OK: 证据已追加")
        else:
            records = read(root, args.idea, args.role)
            print(f"OK: {len(records)} 条证据可见")
        return 0
    except (ValueError, PermissionError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
