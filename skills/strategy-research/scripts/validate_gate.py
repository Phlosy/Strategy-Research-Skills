#!/usr/bin/env python3
"""Enforce user-confirmation gates for Research/Work/Freeze actions."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from sr_yaml import parse_yaml


def _confirmed(doc) -> bool:
    return bool(str(doc.get("user_confirmed_at") or "").strip())


def validate_research(task_path) -> tuple[bool, list[str]]:
    doc = parse_yaml(Path(task_path).read_text(encoding="utf-8"))
    errors = []
    if not _confirmed(doc):
        errors.append("user_confirmed_at 未填写：Research Task 未获用户确认")
    for field in ("research_id", "idea_id", "question", "purpose"):
        if not doc.get(field):
            errors.append(f"{field} 缺失")
    if not isinstance(doc.get("required_outputs"), list) or not doc["required_outputs"]:
        errors.append("required_outputs 必须是非空列表")
    return (len(errors) == 0), errors


def validate_work(order_path) -> tuple[bool, list[str]]:
    doc = parse_yaml(Path(order_path).read_text(encoding="utf-8"))
    errors = []
    if not _confirmed(doc):
        errors.append("user_confirmed_at 未填写：Work Order 未获用户确认")
    if not doc.get("single_change"):
        errors.append("single_change 缺失")
    if not doc.get("success_condition"):
        errors.append("success_condition 缺失")
    return (len(errors) == 0), errors


def validate_freeze(contract_path) -> tuple[bool, list[str]]:
    doc = parse_yaml(Path(contract_path).read_text(encoding="utf-8"))
    errors = []
    if not _confirmed(doc):
        errors.append("user_confirmed_at 未填写：Freeze Contract 未获用户确认")
    if doc.get("no_retuning") is not True:
        errors.append("no_retuning 必须为 true")
    return (len(errors) == 0), errors


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("research", "work", "freeze"))
    parser.add_argument("path")
    args = parser.parse_args(argv)
    if args.command == "research":
        ok, errors = validate_research(args.path)
    elif args.command == "work":
        ok, errors = validate_work(args.path)
    else:
        ok, errors = validate_freeze(args.path)
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)
    if ok:
        print(f"OK: {args.command} confirmation gate passed")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
