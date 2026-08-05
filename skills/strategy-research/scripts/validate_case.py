#!/usr/bin/env python3
"""Validate a single Idea Strategy Case: schema, lifecycle, counters, hash."""

from __future__ import annotations

import argparse
import hashlib
import re
import sys
from pathlib import Path

import new_idea
from sr_yaml import parse_yaml


LIFECYCLE_STATUSES = {"active", "paused", "blocked", "closure_proposed", "closed", "superseded"}
CLOSURE_RESULTS = {"frozen", "no_edge", "insufficient_evidence", "exhausted", "stopped_by_user", "superseded"}
MATURITY = {"idea", "brief", "prototype", "candidate", "freeze_ready", "frozen", "rejected"}
ACTION_TYPES = {"discuss", "research", "work", "freeze"}


def validate_case(case_path) -> tuple[bool, list[str]]:
    text = Path(case_path).read_text(encoding="utf-8")
    case = parse_yaml(text)
    errors = []
    for field in ("idea_id", "title", "summary", "objective", "expected_target", "core_hypothesis"):
        if not case.get(field):
            errors.append(f"{field} 缺失")
    lifecycle = case.get("lifecycle") or {}
    if lifecycle.get("status") not in LIFECYCLE_STATUSES:
        errors.append(f"lifecycle.status 非法: {lifecycle.get('status')}")
    if lifecycle.get("closure_result") not in (None, *CLOSURE_RESULTS):
        errors.append(f"closure_result 非法: {lifecycle.get('closure_result')}")
    if lifecycle.get("status") == "closed":
        if lifecycle.get("closure_result") not in CLOSURE_RESULTS:
            errors.append("closed Case 必须设置 closure_result")
        if not lifecycle.get("closed_at"):
            errors.append("closed Case 必须记录 closed_at")
    if case.get("maturity") not in MATURITY:
        errors.append(f"maturity 非法: {case.get('maturity')}")
    if not isinstance(case.get("success_conditions"), list) or not case["success_conditions"]:
        errors.append("success_conditions 必须是非空列表")
    questions = case.get("mandatory_questions") or []
    for question in questions:
        if not question.get("question_id") or question.get("status") not in ("open", "resolved"):
            errors.append(f"mandatory_questions 项非法: {question}")
    counters = case.get("counters") or {}
    for field in ("research_actions", "work_actions", "freeze_attempts", "consecutive_no_progress"):
        if not isinstance(counters.get(field), int) or counters[field] < 0:
            errors.append(f"counters.{field} 必须是非负整数")
    stop_rules = case.get("stop_rules") or {}
    for field in ("max_research_actions", "max_work_actions", "max_freeze_attempts", "same_failure_limit", "no_progress_limit"):
        if not isinstance(stop_rules.get(field), int) or stop_rules[field] < 0:
            errors.append(f"stop_rules.{field} 必须是非负整数")
    action = case.get("current_action") or {}
    if action.get("type") not in ACTION_TYPES:
        errors.append(f"current_action.type 非法: {action.get('type')}")
    expected_hash = new_idea.hash_case(text)
    if case.get("case_hash") != expected_hash:
        errors.append("case_hash 与文件内容不一致")
    return (len(errors) == 0), errors


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case")
    args = parser.parse_args(argv)
    ok, errors = validate_case(args.case)
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)
    if ok:
        print("OK: Case 有效")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
