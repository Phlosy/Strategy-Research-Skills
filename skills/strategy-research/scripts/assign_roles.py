#!/usr/bin/env python3
"""Assign Owner/Challenger/Verifier (and signatories) for an action from the capability matrix."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from sr_yaml import dump_yaml, parse_yaml


def load_matrix() -> dict:
    path = Path(__file__).resolve().parents[1] / "references" / "role-capability-matrix.yaml"
    return parse_yaml(path.read_text(encoding="utf-8"))


def assign(matrix: dict, action: str, domain: str | None = None) -> dict:
    action_cfg = matrix["action_types"].get(action)
    if action_cfg is None:
        raise ValueError(f"unknown action type {action!r}")
    if action in ("initial_discussion", "work_design", "work_evaluation"):
        required = action_cfg.get("required_roles", [])
        optional = action_cfg.get("optional_by_topic", {})
        owner = required[0] if required else None
        challenger = matrix["action_types"]["research"]["default_challenger"]
        verifier = None
        if action == "work_evaluation" and domain:
            verifier = matrix["verifier_by_domain"].get(domain)
        return {
            "action_id": action,
            "role_assignment": {
                "owner": owner,
                "challenger": challenger,
                "verifier": verifier,
                "signatories": action_cfg.get("required_signatories", []),
            },
            "roles": required,
            "optional_roles": optional,
        }
    if action == "research":
        if not domain:
            raise ValueError("research action requires --domain")
        owner = matrix["domain_owner"].get(domain)
        if owner is None:
            raise ValueError(f"unknown domain {domain!r}")
        challenger = matrix["action_types"]["research"]["default_challenger"]
        if domain == "falsification":
            challenger = "statistical_methodologist"
        verifier = matrix["verifier_by_domain"].get(domain)
        roles = [owner, challenger, verifier]
        return {
            "role_assignment": {
                "owner": owner,
                "challenger": challenger,
                "verifier": verifier,
                "signatories": [],
            },
            "roles": [role for role in roles if role],
        }
    if action == "freeze":
        return {
            "role_assignment": {
                "owner": "reproducibility_auditor",
                "challenger": "falsification_lead",
                "verifier": "data_steward",
                "signatories": action_cfg.get("required_signatories", []),
            },
            "roles": action_cfg.get("required_signatories", []),
        }
    raise ValueError(f"unsupported action {action!r}")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--action", required=True, choices=("initial_discussion", "research", "work_design", "work_evaluation", "freeze"))
    parser.add_argument("--domain", default=None)
    parser.add_argument("--market", default="crypto")
    parser.add_argument("--out", default=None)
    args = parser.parse_args(argv)
    try:
        result = assign(load_matrix(), args.action, args.domain)
    except ValueError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    result["market_pack"] = args.market
    text = dump_yaml(result)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"OK: assignment 写入 {args.out}")
    else:
        print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
