#!/usr/bin/env python3
"""Validate execution gates for SR preregistrations and reports (stdlib only)."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


PLACEHOLDER_HINTS = ("replace_me", "yyyy", "xxx", "todo", "null", "none", "~")


def _blank(value) -> bool:
    if value is None:
        return True
    if isinstance(value, bool):
        return False
    text = str(value).strip().lower()
    if text in ("", "null", "none", "~"):
        return True
    return any(hint in text for hint in PLACEHOLDER_HINTS)


def parse_frontmatter(text: str):
    """Parse the flat/subset YAML frontmatter used by SR templates."""
    match = re.match(r"^---\n(.*?)\n---", text, re.DOTALL)
    if not match:
        return None
    data: dict = {}
    parent_key = None
    for raw in match.group(1).splitlines():
        line = raw.rstrip()
        if not line.strip() or line.strip().startswith("#"):
            continue
        stripped = line.lstrip(" ")
        if ":" not in stripped:
            return None
        indent = len(line) - len(stripped)
        key, _, value = stripped.partition(":")
        key = key.strip()
        value = value.strip()
        if value.startswith("#"):
            value = value.split("#", 1)[0].strip()
        if indent > 0:
            if parent_key is None or not isinstance(data.get(parent_key), dict):
                return None
            target = data[parent_key]
        else:
            target = data
        if not value:
            target[key] = {}
            if indent == 0:
                parent_key = key
            continue
        target[key] = value
        if indent == 0:
            parent_key = None
    return data


def validate_preregistration(path) -> tuple[bool, list[str]]:
    """Preregistration is confirmed and the fold plan is fully locked."""
    text = Path(path).read_text(encoding="utf-8")
    fm = parse_frontmatter(text)
    if fm is None:
        return False, ["无法解析 YAML frontmatter"]
    errors = []
    if _blank(fm.get("user_confirmed_at")):
        errors.append("user_confirmed_at 未填写：预注册未获用户确认，禁止进入实现/实验")
    wf = fm.get("walk_forward")
    if not isinstance(wf, dict):
        errors.append("walk_forward 缺失或格式错误")
    else:
        for field in ("train", "validation", "locked_test", "step"):
            if _blank(wf.get(field)):
                errors.append(f"walk_forward.{field} 未锁定")
    for field in ("purge", "embargo", "stop_gate"):
        if _blank(fm.get(field)):
            errors.append(f"{field} 未锁定")
    budget = fm.get("parameter_budget")
    if budget is None or _blank(budget):
        errors.append("parameter_budget 未锁定")
    else:
        try:
            if int(str(budget)) < 0:
                errors.append("parameter_budget 必须 >= 0")
        except ValueError:
            errors.append("parameter_budget 必须是整数")
    return (len(errors) == 0), errors


def validate_report(path) -> tuple[bool, list[str]]:
    """Report declares locked-fold single evaluation and per-fold results."""
    fm = parse_frontmatter(Path(path).read_text(encoding="utf-8"))
    if fm is None:
        return False, ["无法解析 YAML frontmatter"]
    errors = []
    if str(fm.get("locked_test_evaluated_once", "")).strip().lower() != "true":
        errors.append("locked_test_evaluated_once 必须为 true：锁定折只允许评价一次")
    folds = str(fm.get("fold_results", "")).replace(" ", "")
    if "locked" not in folds:
        errors.append("fold_results 必须包含 locked 折")
    if not any(not _blank(fm.get(key)) for key in ("parent_sha256", "candidate_sha256")):
        errors.append("未记录父/基工件 SHA-256")
    return (len(errors) == 0), errors


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("preregistration", "report"))
    parser.add_argument("path")
    args = parser.parse_args(argv)
    if args.command == "preregistration":
        ok, errors = validate_preregistration(args.path)
    else:
        ok, errors = validate_report(args.path)
    if ok:
        print(f"OK: {args.command} gate passed")
        return 0
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
