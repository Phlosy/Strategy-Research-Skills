#!/usr/bin/env python3
"""Validate a post-failure pivot proposal before it enters a new preregistration."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


EV_TOKEN = re.compile(r"EV-[A-Za-z0-9_-]+")
FAMILY_LINE = re.compile(r"假设族[:：]\s*(\S+)")
CHANGE_MARKERS = ("与上轮", "与上一", "相对上", "changed", "差异", "新机制")
EXPLORATORY_MARKERS = ("探索性", "exploratory: true", "无外部来源")
OVERRIDE_MARKERS = ("用户覆盖", "override")


def _parse_frontmatter(text: str):
    match = re.match(r"^---\n(.*?)\n---", text, re.DOTALL)
    if not match:
        return {}
    data = {}
    for raw in match.group(1).splitlines():
        line = raw.rstrip()
        if not line.strip() or line.strip().startswith("#"):
            continue
        if ":" not in line:
            continue
        key, _, value = line.partition(":")
        if value.strip():
            data[key.strip()] = value.strip().split("#", 1)[0].strip()
    return data


def _case_family(case_text: str) -> tuple[str | None, int]:
    fm = _parse_frontmatter(case_text)
    family = fm.get("hypothesis_family")
    attempts = 0
    try:
        attempts = int(fm.get("family_attempts", "0"))
    except (TypeError, ValueError):
        attempts = 0
    if not family:
        line = FAMILY_LINE.search(case_text)
        family = line.group(1) if line else None
    return family, attempts


def validate_pivot(proposal, case, ledger) -> tuple[bool, list[str], list[str]]:
    proposal_text = Path(proposal).read_text(encoding="utf-8")
    case_text = Path(case).read_text(encoding="utf-8")
    records = {}
    for line in Path(ledger).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        record = json.loads(line)
        records[record["evidence_id"]] = record
    errors, warnings = [], []

    fm = _parse_frontmatter(proposal_text)
    family = fm.get("hypothesis_family")
    if not family:
        line = FAMILY_LINE.search(proposal_text)
        family = line.group(1) if line else None
    if not family:
        errors.append("转向文档缺少 hypothesis_family（假设族）")

    if not any(marker in proposal_text for marker in CHANGE_MARKERS):
        errors.append("转向文档未说明相对上一轮失败的差异点（与上轮/差异/新机制等）")

    ev_ids = set(EV_TOKEN.findall(proposal_text))
    unknown = sorted(ev_id for ev_id in ev_ids if ev_id not in records)
    if unknown:
        errors.append(f"转向文档引用不存在的 Evidence ID: {', '.join(unknown)}")
    exploratory = any(marker in proposal_text for marker in EXPLORATORY_MARKERS)
    if not ev_ids and not exploratory:
        errors.append("转向方向未引用任何外部来源（EV ID），也未标注“探索性”")

    case_family, attempts = _case_family(case_text)
    same_family = bool(family and case_family and family == case_family)
    if same_family and attempts >= 3:
        if not any(marker in proposal_text for marker in OVERRIDE_MARKERS):
            errors.append(
                f"同一机制族已失败 {attempts} 次，该族硬停；除非文档记录“用户覆盖”"
            )
    elif same_family and attempts >= 2 and len(ev_ids) < 2:
        errors.append(
            "同一机制族失败 ≥2 次：本次同族尝试必须引用至少 2 个不同的外部 Evidence ID，否则应换族"
        )
    if exploratory and not ev_ids:
        warnings.append("探索性方向：无外部来源，只能由用户明确选择后执行一次")
    return (len(errors) == 0), errors, warnings


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("proposal", help="转向文档")
    parser.add_argument("case", help="Strategy Case（含 hypothesis_family / family_attempts）")
    parser.add_argument("ledger", help="Evidence Ledger JSONL")
    args = parser.parse_args(argv)
    ok, errors, warnings = validate_pivot(args.proposal, args.case, args.ledger)
    for warning in warnings:
        print(f"WARN: {warning}")
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)
    if ok:
        print("OK: pivot proposal satisfies external-evidence and family-cap rules")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
