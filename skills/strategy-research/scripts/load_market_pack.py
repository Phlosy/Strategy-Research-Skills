#!/usr/bin/env python3
"""Resolve and validate a Market Pack for a market, merging common + market YAML."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import sr_project
from sr_yaml import dump_yaml, parse_yaml


MARKETS = ("equities", "futures", "options", "crypto", "rates-bonds", "fx")
REQUIRED_KEYS = ("market_id", "name", "data_contract", "execution_rules", "risk_rules", "research_checklist", "sources")


def pack_dir(skill_root: Path) -> Path:
    return skill_root / "market-packs"


def load_market_pack(market: str, skill_root: Path | None = None) -> dict:
    if market not in MARKETS:
        raise ValueError(f"unknown market {market!r}; supported: {', '.join(MARKETS)}")
    root = Path(skill_root or Path(__file__).resolve().parents[1])
    packs = pack_dir(root)
    common = parse_yaml((packs / "common/market-pack.yaml").read_text(encoding="utf-8"))
    specific = parse_yaml((packs / market / "market-pack.yaml").read_text(encoding="utf-8"))
    merged = dict(common)
    merged.update(specific)
    merged["pack_sources"] = [f"market-packs/common", f"market-packs/{market}"]
    return merged


def validate_market_pack(pack: dict) -> tuple[bool, list[str]]:
    errors = []
    for key in REQUIRED_KEYS:
        if key not in pack:
            errors.append(f"missing required key: {key}")
    for key in ("execution_rules", "risk_rules", "research_checklist"):
        if not isinstance(pack.get(key), list) or not pack[key]:
            errors.append(f"{key} must be a non-empty list")
    return (len(errors) == 0), errors


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--market", required=True)
    parser.add_argument("--out", default=None, help="写出合并后的 Market Pack 上下文 YAML")
    parser.add_argument("--role", default=None, help="内置工具权限：role_id 必须允许 market_pack.read")
    args = parser.parse_args(argv)
    if args.role:
        import sr_tools

        sr_tools.guard(args.role, "market_pack.read", None)
    try:
        pack = load_market_pack(args.market)
    except ValueError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    ok, errors = validate_market_pack(pack)
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)
    if not ok:
        return 1
    text = dump_yaml(pack)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"OK: Market Pack {args.market} 写入 {args.out}")
    else:
        print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
