#!/usr/bin/env python3
"""Validate signoffs and vetoes: domain authority, Alex cannot cancel, user override records."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from sr_yaml import parse_yaml


SIGNOFF_STATUSES = {"pass", "conditional_pass", "fail", "not_applicable", "insufficient_evidence"}


def load_manifest() -> dict:
    path = Path(__file__).resolve().parents[1] / "references" / "role-source-manifest.json"
    return json.loads(path.read_text(encoding="utf-8"))["roles"]


def load_artifact(path: Path):
    return json.loads(path.read_text(encoding="utf-8")) if path.suffix == ".json" else parse_yaml(path.read_text(encoding="utf-8"))


def validate_signoffs(assignment_path, artifacts_dir, case_path=None) -> tuple[bool, list[str]]:
    assignment = parse_yaml(Path(assignment_path).read_text(encoding="utf-8"))
    ra = assignment.get("role_assignment") or {}
    manifest = load_manifest()
    errors = []
    required_signatories = ra.get("signatories") or []
    artifacts = {}
    for role in required_signatories:
        candidates = list(Path(artifacts_dir).glob(f"{role}.*"))
        if not candidates:
            errors.append(f"缺少签署角色 {role} 的产物")
            continue
        artifacts[role] = load_artifact(candidates[0])
    case = None
    if case_path:
        case = parse_yaml(Path(case_path).read_text(encoding="utf-8"))
    for role, artifact in artifacts.items():
        signoff = artifact.get("signoff") or {}
        if signoff.get("status") not in SIGNOFF_STATUSES:
            errors.append(f"{role}: signoff.status 非法或缺失")
        veto = artifact.get("veto") or {}
        if veto.get("active"):
            for field in ("domain", "rule_id", "evidence_ids", "reason", "remediation"):
                if veto.get(field) in (None, "", [], {}):
                    errors.append(f"{role}: veto 缺少 {field}")
            config = manifest.get(role) or {}
            allowed_rules = {rule["rule_id"] for rule in config.get("veto_rules", [])}
            if veto.get("rule_id") not in allowed_rules:
                errors.append(f"{role}: veto rule_id {veto.get('rule_id')} 不在其领域否决清单中")
            if veto.get("overridden"):
                if role == "research_chair":
                    errors.append("Alex 不得取消专业否决")
                override = veto.get("override_record") or {}
                for field in ("overridden_rule_id", "reason", "original_veto", "recorded_at"):
                    if override.get(field) in (None, ""):
                        errors.append(f"{role}: 用户覆盖记录缺少 {field}")
                rule_info = next((r for r in config.get("veto_rules", []) if r.get("rule_id") == veto.get("rule_id")), {})
                if rule_info.get("integrity") and not override:
                    errors.append(f"{role}: 完整性否决（{veto.get('rule_id')}）不得被无记录覆盖")
    if case:
        for override in case.get("user_overrides") or []:
            for field in ("overridden_rule_id", "reason", "original_veto", "recorded_at"):
                if override.get(field) in (None, ""):
                    errors.append(f"Case 用户覆盖记录缺少 {field}")
    return (len(errors) == 0), errors


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assignment")
    parser.add_argument("--artifacts", required=True)
    parser.add_argument("--case", default=None)
    args = parser.parse_args(argv)
    ok, errors = validate_signoffs(args.assignment, args.artifacts, args.case)
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)
    if ok:
        print("OK: 签署与否决记录有效")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
