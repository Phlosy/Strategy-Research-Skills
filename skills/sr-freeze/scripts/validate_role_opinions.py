#!/usr/bin/env python3
"""Validate role opinion sections against per-role source manifest (stdlib only)."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


ROLE_HEADER = re.compile(
    r"^#{0,3}\s*(Sophia|Marcus|Quinn|Maya|Ethan|Riley|Nora|Felix)｜", re.MULTILINE
)
EV_TOKEN = re.compile(r"EV-[A-Za-z0-9_-]+")
DISCLOSURE_MARKERS = ("unverified", "disputed", "未核验", "存疑", "待核验", "不可用")


def load_manifest(path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))["roles"]


def load_ledger(path) -> dict:
    records = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        record = json.loads(line)
        records[record["evidence_id"]] = record
    return records


def split_sections(text: str) -> list[tuple[str, str]]:
    matches = list(ROLE_HEADER.finditer(text))
    sections = []
    for index, match in enumerate(matches):
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        sections.append((match.group(1), text[start:end]))
    return sections


def validate_opinions(discussion, ledger, manifest) -> tuple[bool, list[str], list[str]]:
    sections = split_sections(Path(discussion).read_text(encoding="utf-8"))
    records = load_ledger(ledger)
    errors, warnings = [], []
    if not sections:
        return False, ["未找到角色意见小节（需要 Name｜职位 标题）"], []
    for role, body in sections:
        config = manifest.get(role)
        if config is None:
            continue
        ev_ids = set(EV_TOKEN.findall(body))
        for ev_id in sorted(ev_ids):
            record = records.get(ev_id)
            if record is None:
                errors.append(f"{role}: 引用了不存在的 Evidence ID {ev_id}")
                continue
            if record.get("status") in ("unverified", "disputed") and not any(
                marker in body for marker in DISCLOSURE_MARKERS
            ):
                warnings.append(
                    f"{role}: {ev_id} 状态为 {record['status']}，意见中未披露状态"
                )
        for concept, markers in config.get("required_concepts", {}).items():
            if not any(marker in body for marker in markers):
                errors.append(f"{role}: 缺少强制要素「{concept}」（{ ' / '.join(markers[:2]) }…）")
        kind = config.get("require_evidence_kind")
        if kind and ev_ids and not any(
            records.get(ev_id, {}).get("evidence_kind") == kind for ev_id in ev_ids
        ):
            warnings.append(f"{role}: 未引用任何 {kind} 类证据")
        hints = config.get("publisher_hints", [])
        if hints and ev_ids:
            publishers = [
                source.get("publisher", "")
                for ev_id in ev_ids
                for source in records.get(ev_id, {}).get("sources", [])
            ]
            if not any(any(hint in publisher for hint in hints) for publisher in publishers):
                warnings.append(f"{role}: 引用来源的发布方未命中专属来源提示词")
    return (len(errors) == 0), errors, warnings


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("discussion", help="含角色意见小节的文档")
    parser.add_argument("ledger", help="Evidence Ledger JSONL")
    parser.add_argument(
        "--manifest",
        default=str(Path(__file__).resolve().parents[1] / "references" / "role-source-manifest.json"),
    )
    args = parser.parse_args(argv)
    manifest = load_manifest(args.manifest)
    ok, errors, warnings = validate_opinions(args.discussion, args.ledger, manifest)
    for warning in warnings:
        print(f"WARN: {warning}")
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)
    if ok:
        print("OK: role opinions satisfy per-role constraints")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
