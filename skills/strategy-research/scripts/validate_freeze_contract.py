#!/usr/bin/env python3
"""Validate a Freeze Contract: no retuning, independent data, stress matrix."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from sr_yaml import parse_yaml


REQUIRED_STRESS = ("费用", "滑点", "延迟", "参数", "最佳五笔", "开始日期", "年度", "蒙特卡洛")
PLACEHOLDER_HINTS = ("replace_me", "xxx", "todo", "null")


def _blank(value) -> bool:
    if value is None:
        return True
    text = str(value).strip().lower()
    return not text or any(hint in text for hint in PLACEHOLDER_HINTS)


def validate_freeze_contract(contract_path) -> tuple[bool, list[str]]:
    contract = parse_yaml(Path(contract_path).read_text(encoding="utf-8"))
    errors = []
    for field in ("freeze_id", "idea_id", "candidate_id", "candidate_hash"):
        if _blank(contract.get(field)):
            errors.append(f"{field} 缺失或未填写")
    if contract.get("no_retuning") is not True:
        errors.append("no_retuning 必须为 true")
    independent = contract.get("independent_data") or {}
    if _blank(independent.get("data")) or _blank(independent.get("hash")):
        errors.append("independent_data.data/hash 缺失")
    if not isinstance(contract.get("thresholds"), dict) or not contract["thresholds"]:
        errors.append("thresholds 必须是非空映射")
    if _blank(contract.get("random_seed")):
        errors.append("random_seed 缺失")
    matrix = contract.get("stress_matrix") or []
    joined = " ".join(str(item) for item in matrix)
    for keyword in REQUIRED_STRESS:
        if keyword not in joined:
            errors.append(f"stress_matrix 缺少 {keyword} 压力项")
    return (len(errors) == 0), errors


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("contract")
    args = parser.parse_args(argv)
    ok, errors = validate_freeze_contract(args.contract)
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)
    if ok:
        print("OK: Freeze Contract 有效")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
