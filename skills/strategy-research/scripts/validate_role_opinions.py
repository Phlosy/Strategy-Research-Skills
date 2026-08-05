#!/usr/bin/env python3
"""Compatibility entry: legacy opinion format is deprecated; delegate to new role validators."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import validate_role_artifacts
import validate_role_assignments
import validate_role_diversity
import validate_role_signoffs


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assignment", required=True)
    parser.add_argument("--artifacts", required=True)
    parser.add_argument("--legacy-discussion", default=None, help="旧格式文档（仅提示弃用，不再作为有效输出）")
    args = parser.parse_args(argv)
    errors = []
    ok, assignment_errors = validate_role_assignments.validate_assignment(args.assignment)
    errors.extend(assignment_errors)
    assignment = __import__("sr_yaml", fromlist=["parse_yaml"]).parse_yaml(
        Path(args.assignment).read_text(encoding="utf-8")
    )
    ra = assignment.get("role_assignment") or {}
    roles = [ra.get("owner"), ra.get("challenger"), ra.get("verifier")] + list(ra.get("signatories") or [])
    schemas = Path(__file__).resolve().parents[1] / "schemas"
    for role in roles:
        if not role:
            continue
        candidates = list(Path(args.artifacts).glob(f"{role}.*"))
        if not candidates:
            errors.append(f"{role}: 缺少专属产物")
            continue
        ok, artifact_errors = validate_role_artifacts.validate_artifact(candidates[0], role, schemas)
        errors.extend(artifact_errors)
    ok, signoff_errors = validate_role_signoffs.validate_signoffs(args.assignment, args.artifacts)
    errors.extend(signoff_errors)
    _, _, diversity_warnings = validate_role_diversity.validate_diversity(args.assignment, args.artifacts)
    if args.legacy_discussion:
        print("WARN: 旧“观点/事实/推断/反证/建议实验”意见格式已弃用，不再作为有效输出", file=sys.stderr)
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)
    for warning in diversity_warnings:
        print(f"WARN: {warning}")
    if errors:
        return 1
    print("OK: role opinions 已按新验证器校验通过（专属产物 + 分配 + 签署）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
