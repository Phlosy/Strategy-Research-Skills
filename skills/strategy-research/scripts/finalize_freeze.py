#!/usr/bin/env python3
"""Finalize Freeze only when contract unchanged, all signoffs pass, no veto, hashes stable."""

from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

import sr_state
from sr_yaml import dump_yaml, parse_yaml


RESULTS = {"frozen", "rejected", "insufficient_evidence", "invalid_freeze", "cancelled"}


def finalize_freeze(project_root, idea_id: str, freeze_id: str, result: str, artifacts_dir=None) -> dict:
    if result not in RESULTS:
        raise ValueError(f"result 必须是 {sorted(RESULTS)}")
    idea = sr_state.idea_dir(project_root, idea_id)
    freeze_path = idea / "freeze" / f"{freeze_id}.yaml"
    if not freeze_path.is_file():
        raise ValueError(f"缺少 Freeze 记录 {freeze_path}")
    freeze = parse_yaml(freeze_path.read_text(encoding="utf-8"))
    if freeze.get("status") != "running":
        raise ValueError("finalize 只允许 running 状态的 Freeze")
    contract_path = idea / "freeze" / f"{freeze_id}-contract.yaml"
    if contract_path.is_file() and sr_state.sha256_file(contract_path) != freeze.get("contract_hash"):
        raise ValueError("Freeze Contract 在运行期间被修改")
    if result == "frozen":
        if not contract_path.is_file():
            raise ValueError("缺少可核验的 Freeze Contract 文件")
        contract = parse_yaml(contract_path.read_text(encoding="utf-8"))
        if contract.get("no_retuning") is not True:
            raise ValueError("no_retuning 必须为 true")
        signoffs = {}
        vetoes = []
        if artifacts_dir:
            for path in Path(artifacts_dir).glob("*.*"):
                artifact = _load(path)
                if (artifact.get("veto") or {}).get("active"):
                    vetoes.append(artifact["veto"])
                if artifact.get("signoff"):
                    signoffs[path.stem] = artifact["signoff"]
        if vetoes:
            raise ValueError(f"存在 Active Veto: {vetoes[0].get('rule_id')}")
        required = contract.get("required_signatories") or []
        missing = [r for r in required if r not in signoffs]
        if missing:
            raise ValueError(f"缺少必需签署: {missing}")
        failing = [k for k, v in signoffs.items() if v.get("status") == "fail"]
        if failing:
            raise ValueError(f"存在 Fail 签署: {failing}")
        repro = signoffs.get("reproducibility_auditor") or {}
        if repro.get("status") not in ("pass", "conditional_pass"):
            raise ValueError("Reproducibility Auditor 未通过，不得 frozen")
        candidate_path = idea / "candidates" / f"{freeze.get('candidate_id')}.yaml"
        if not candidate_path.is_file() or sr_state.sha256_file(candidate_path) != freeze.get("candidate_hash"):
            raise ValueError("Candidate 哈希与开始 Freeze 时不一致")
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    freeze["status"] = "completed"
    freeze["result_status"] = result
    freeze["finalized_at"] = now
    freeze_path.write_text(dump_yaml(freeze), encoding="utf-8")
    case = sr_state.load_case(project_root, idea_id)
    if result == "frozen":
        case["current_candidate"]["status"] = "frozen"
        case["maturity"] = "frozen"
    elif result == "rejected":
        case["current_candidate"]["status"] = "freeze_rejected"
    case["current_action"] = {"type": "freeze", "id": freeze_id, "status": "completed"}
    sr_state.write_case(project_root, idea_id, case)
    sr_state.append_activity(project_root, idea_id, "freeze_finalized", f"{freeze_id} -> {result}")
    sr_state.sync_and_render(project_root)
    return {"freeze_id": freeze_id, "result": result}


def _load(path: Path):
    import json
    from sr_yaml import parse_yaml as py
    return json.loads(path.read_text(encoding="utf-8")) if path.suffix == ".json" else py(path.read_text(encoding="utf-8"))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", default=None)
    parser.add_argument("--idea", required=True)
    parser.add_argument("--freeze", required=True)
    parser.add_argument("--result", required=True)
    parser.add_argument("--artifacts", default=None)
    args = parser.parse_args(argv)
    root = Path(args.project or Path.cwd()).resolve()
    try:
        result = finalize_freeze(root, args.idea, args.freeze, args.result, args.artifacts)
    except (ValueError, PermissionError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(f"OK: {result['freeze_id']} -> {result['result']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
