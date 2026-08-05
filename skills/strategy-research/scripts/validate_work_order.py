#!/usr/bin/env python3
"""Validate a Work Order: single change, data contract, evaluation, budget."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from sr_yaml import parse_yaml


WORK_TYPES = {
    "prototype", "baseline_replication", "rule_change", "ablation", "regime_analysis",
    "parameter_sensitivity", "data_extension", "cross_asset_validation", "cost_test",
    "negative_control", "implementation_repair", "replication",
}


def validate_work_order(order_path) -> tuple[bool, list[str]]:
    order = parse_yaml(Path(order_path).read_text(encoding="utf-8"))
    errors = []
    for field in ("work_id", "idea_id", "question", "baseline", "single_change"):
        if not order.get(field):
            errors.append(f"{field} 缺失")
    if order.get("work_type") not in WORK_TYPES:
        errors.append(f"work_type 非法: {order.get('work_type')}")
    single = str(order.get("single_change") or "")
    if any(marker in single for marker in ("和", "与", "、", ",", "，", "+")):
        errors.append("single_change 包含多个概念连接词，必须只含一个主要概念变化")
    data_contract = order.get("data_contract") or {}
    for field in ("data", "range", "version", "hash"):
        if not data_contract.get(field):
            errors.append(f"data_contract.{field} 缺失")
    for field in ("evaluation", "success_condition", "parameter_budget"):
        if not order.get(field):
            errors.append(f"{field} 缺失")
    if not isinstance(order.get("prohibited"), list) or not order["prohibited"]:
        errors.append("prohibited 必须是非空列表")
    return (len(errors) == 0), errors


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("order")
    args = parser.parse_args(argv)
    ok, errors = validate_work_order(args.order)
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)
    if ok:
        print("OK: Work Order 有效")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
