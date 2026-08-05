#!/usr/bin/env python3
"""Machine validation for Market Packs: schema, per-market required rules, uniqueness, work-order and signoff gates."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import load_market_pack
from sr_yaml import parse_yaml


REQUIRED_MARKET_RULES = {
    "equities": ["price_adjustment", "delisting"],
    "futures": ["dominant_contract", "continuous_contract"],
    "options": ["chain_snapshot", "bid_ask"],
    "crypto": ["funding_rate", "mark_price"],
    "rates-bonds": ["clean_dirty_price", "accrued_interest"],
    "fx": ["spot_date", "swap_points"],
}


def rule_ids(pack: dict) -> list[str]:
    market = str(pack.get("market_id", "")).upper().replace("-", "_")
    ids = []
    for category in ("data_contract", "execution_rules", "risk_rules"):
        items = pack.get(category, {}) if isinstance(pack.get(category), dict) else {}
        for index, key in enumerate(items, start=1):
            ids.append(f"{market}-{key.upper()}-{index:03d}")
    return ids


def validate_pack(pack: dict) -> tuple[bool, list[str]]:
    ok, errors = load_market_pack.validate_market_pack(pack)
    if not ok:
        return False, errors
    market = pack.get("market_id")
    for key in REQUIRED_MARKET_RULES.get(market, []):
        if key not in pack.get("data_contract", {}):
            errors.append(f"{market}: 缺少强制数据规则 {key}")
    ids = rule_ids(pack)
    if len(ids) != len(set(ids)):
        errors.append("派生 rule_id 不唯一")
    return (len(errors) == 0), errors


def check_work_order(order_path, pack: dict) -> tuple[bool, list[str]]:
    order = parse_yaml(Path(order_path).read_text(encoding="utf-8"))
    errors = []
    if order.get("market_pack") != pack.get("market_id"):
        errors.append(f"Work Order 声明 {order.get('market_pack')}，与 Pack {pack.get('market_id')} 不一致")
    return (len(errors) == 0), errors


def check_signoff(pack: dict, artifact: dict, role: str) -> tuple[bool, list[str]]:
    missing = [key for key in REQUIRED_MARKET_RULES.get(pack.get("market_id"), []) if key not in pack.get("data_contract", {})]
    if missing:
        signoff = artifact.get("signoff") or {}
        if signoff.get("status") in ("pass", "conditional_pass"):
            return False, [f"{role}: Pack 缺失强制规则 {missing} 时 Sign-off 不得 Pass"]
    return True, []


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--market", required=True)
    sub = parser.add_subparsers(dest="command")
    p = sub.add_parser("work-order"); p.add_argument("--order", required=True)
    s = sub.add_parser("signoff"); s.add_argument("--artifact", required=True); s.add_argument("--role", required=True)
    args = parser.parse_args(argv)
    try:
        pack = load_market_pack.load_market_pack(args.market)
    except ValueError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    ok, errors = validate_pack(pack)
    if ok and args.command == "work-order":
        ok, errors = check_work_order(args.order, pack)
    if ok and args.command == "signoff":
        artifact = json.loads(Path(args.artifact).read_text(encoding="utf-8")) if args.artifact.endswith(".json") else parse_yaml(Path(args.artifact).read_text(encoding="utf-8"))
        ok, errors = check_signoff(pack, artifact, args.role)
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)
    if ok:
        print(f"OK: Market Pack {args.market} 规则校验通过")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
