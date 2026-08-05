#!/usr/bin/env python3
"""Validate a role artifact against its role-specific schema."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from sr_yaml import parse_yaml


def load_schema(role_id: str, schemas_root: Path) -> dict:
    mapping = {
        "research_chair": "research-chair",
        "mechanism_analyst": "mechanism-analyst",
        "falsification_lead": "falsification-lead",
        "data_steward": "data-steward",
        "statistical_methodologist": "statistical-methodologist",
        "regime_analyst": "regime-analyst",
        "execution_analyst": "execution-analyst",
        "risk_analyst": "risk-analyst",
        "reproducibility_auditor": "reproducibility-auditor",
        "event_macro_analyst": "event-macro-analyst",
        "fundamental_analyst": "fundamental-analyst",
    }
    return json.loads((schemas_root / "roles" / f"{mapping[role_id]}.schema.json").read_text(encoding="utf-8"))


def validate_artifact(artifact_path, role_id, schemas_root: Path) -> tuple[bool, list[str]]:
    text = Path(artifact_path).read_text(encoding="utf-8")
    artifact = json.loads(text) if str(artifact_path).endswith(".json") else parse_yaml(text)
    schema = load_schema(role_id, schemas_root)
    errors = []
    if artifact.get("artifact_type") != schema.get("artifact_type"):
        errors.append(
            f"artifact_type 应为 {schema.get('artifact_type')}，实际 {artifact.get('artifact_type')}"
        )
    for field in schema.get("required_fields", []):
        value = artifact.get(field)
        if value in (None, "", [], {}):
            errors.append(f"缺少必需字段 {field}")
    allowed = {"artifact_type", "role_id"} | set(schema.get("required_fields", [])) | set(schema.get("allowed_extra_fields", []))
    unexpected = sorted(set(artifact.keys()) - allowed)
    if unexpected:
        errors.append(f"包含 Schema 未允许的字段（可能越界）: {', '.join(unexpected)}")
    return (len(errors) == 0), errors


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifact")
    parser.add_argument("--role", required=True)
    args = parser.parse_args(argv)
    schemas_root = Path(__file__).resolve().parents[1] / "schemas"
    ok, errors = validate_artifact(args.artifact, args.role, schemas_root)
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)
    if ok:
        print("OK: role artifact 符合专属 Schema")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
