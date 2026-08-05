#!/usr/bin/env python3
"""Validate role assignments: distinct owner/challenger/verifier, known roles, action rules."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import assign_roles
from sr_yaml import parse_yaml


def load_manifest_roles() -> set[str]:
    path = Path(__file__).resolve().parents[1] / "references" / "role-source-manifest.json"
    return set(json.loads(path.read_text(encoding="utf-8"))["roles"].keys())


def validate_assignment(assignment_path) -> tuple[bool, list[str]]:
    assignment = parse_yaml(Path(assignment_path).read_text(encoding="utf-8"))
    errors = []
    for field in ("action_id", "idea_id", "market_pack", "role_assignment", "required_artifacts"):
        if field not in assignment:
            errors.append(f"{field} 缺失")
    ra = assignment.get("role_assignment") or {}
    owner, challenger, verifier = ra.get("owner"), ra.get("challenger"), ra.get("verifier")
    roles = [owner, challenger, verifier]
    if len({role for role in roles if role}) < len([role for role in roles if role]):
        errors.append("owner/challenger/verifier 必须互不相同")
    known = load_manifest_roles()
    for role in roles + list(ra.get("signatories") or []):
        if role and role not in known:
            errors.append(f"未知角色 {role}")
    matrix = assign_roles.load_matrix()
    action_cfg = matrix["action_types"].get(assignment.get("action_id"))
    if action_cfg and assignment.get("action_id") == "freeze":
        required_signatories = set(action_cfg.get("required_signatories", []))
        actual = set(ra.get("signatories") or [])
        if required_signatories - actual:
            errors.append(f"Freeze 缺少签署者: {sorted(required_signatories - actual)}")
    max_roles = matrix.get("selection_defaults", {}).get("max_roles_per_action", 5)
    if len({role for role in roles + list(ra.get("signatories") or []) if role}) > max_roles:
        errors.append(f"角色数量超过上限 {max_roles}")
    return (len(errors) == 0), errors


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assignment")
    args = parser.parse_args(argv)
    ok, errors = validate_assignment(args.assignment)
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)
    if ok:
        print("OK: role assignment 有效")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
