#!/usr/bin/env python3
"""Diagnose role convergence/overlap without forcing disagreement (warnings, not blocks)."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from sr_yaml import parse_yaml


EV_TOKEN = re.compile(r"EV-[A-Za-z0-9_-]+")


def _load_artifact(path: Path):
    if path.suffix == ".json":
        return json.loads(path.read_text(encoding="utf-8"))
    return parse_yaml(path.read_text(encoding="utf-8"))


def _text_of(artifact) -> str:
    return json.dumps(artifact, ensure_ascii=False)


def _common_paragraphs(texts, min_len=80) -> list[tuple[str, str, str]]:
    """Return (role_a, role_b, fragment) for any pair sharing a long substring."""
    found = []
    names = list(texts)
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            base = texts[names[i]]
            for index in range(len(base) - min_len):
                fragment = base[index : index + min_len]
                if fragment in texts[names[j]]:
                    found.append((names[i], names[j], fragment))
                    break
    return found


def validate_diversity(assignment_path, artifacts_dir, schema_role=None) -> tuple[bool, list[str], list[str]]:
    assignment = parse_yaml(Path(assignment_path).read_text(encoding="utf-8"))
    ra = assignment.get("role_assignment") or {}
    assigned = list(dict.fromkeys([ra.get("owner"), ra.get("challenger"), ra.get("verifier")] + list(ra.get("signatories") or [])))
    assigned = [role for role in assigned if role]
    errors, warnings = [], []
    artifacts = {}
    for role in assigned:
        candidates = list(Path(artifacts_dir).glob(f"{role}.*"))
        if not candidates:
            errors.append(f"{role}: 缺少专属产物")
            continue
        artifacts[role] = _load_artifact(candidates[0])
    if not artifacts:
        return False, errors, warnings
    texts = {role: _text_of(artifact) for role, artifact in artifacts.items()}
    evidence_sets = {role: set(EV_TOKEN.findall(text)) for role, text in texts.items()}
    if len(artifacts) >= 2:
        base_ev = evidence_sets.get(assigned[0], set())
        shared_ratio = len(base_ev & evidence_sets.get(assigned[1], set())) / max(1, len(base_ev | evidence_sets.get(assigned[1], set())))
        if base_ev and shared_ratio > 0.8:
            warnings.append(f"{assigned[0]} 与 {assigned[1]} 引用证据集重合率 {shared_ratio:.0%}，缺少各自独有的证据责任")
        shared = _common_paragraphs(texts)
        if shared:
            a, b, fragment = shared[0]
            warnings.append(f"{a} 与 {b} 存在相同段落（{len(fragment)} 字符片段），可能来自文本复制")
    for role, artifact in artifacts.items():
        blank_fields = [key for key, value in artifact.items() if value in (None, "", [], {})]
        if blank_fields:
            warnings.append(f"{role}: 产物中存在空白字段 {blank_fields}，缺少角色独有发现")
    return (len(errors) == 0), errors, warnings


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assignment")
    parser.add_argument("--artifacts", required=True)
    args = parser.parse_args(argv)
    ok, errors, warnings = validate_diversity(args.assignment, args.artifacts)
    for warning in warnings:
        print(f"WARN: {warning}")
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)
    if ok:
        print("OK: 角色产物结构差异满足要求（合法共识不阻断）")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
