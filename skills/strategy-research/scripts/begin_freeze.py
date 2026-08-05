#!/usr/bin/env python3
"""Begin Freeze only when Candidate, hashes, contract, confirmation and veto gates pass."""

from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

import action_manager
import sr_state
import validate_freeze_contract
import validate_gate
from sr_yaml import dump_yaml, parse_yaml


def begin_freeze(project_root, idea_id: str, freeze_id: str, contract_path: str, artifacts_dir=None) -> dict:
    case = sr_state.load_case(project_root, idea_id)
    sr_state.assert_writable(case)
    contract = parse_yaml(Path(contract_path).read_text(encoding="utf-8"))
    ok, errors = validate_freeze_contract.validate_freeze_contract(contract_path)
    if not ok:
        raise ValueError(f"Freeze Contract 校验失败: {errors}")
    ok, errors = validate_gate.validate_freeze(contract_path)
    if not ok:
        raise ValueError(f"Freeze 未获用户确认: {errors}")
    candidate = case.get("current_candidate") or {}
    if candidate.get("status") != "promoted":
        raise ValueError("begin_freeze 要求存在已晋升 Candidate")
    candidate_path = sr_state.idea_dir(project_root, idea_id) / "candidates" / f"{candidate['candidate_id']}.yaml"
    stored = parse_yaml(candidate_path.read_text(encoding="utf-8"))
    if contract.get("candidate_hash") != sr_state.sha256_file(candidate_path):
        raise ValueError("Freeze Contract 的 candidate_hash 与 Candidate 文件哈希不一致")
    open_actions = [a for a in action_manager.list_actions(project_root, idea_id) if a.get("status") in ("planned", "awaiting_confirmation", "confirmed", "running")]
    if open_actions:
        raise ValueError(f"存在未结束 Action {open_actions[0]['action_id']}")
    if artifacts_dir:
        for path in Path(artifacts_dir).glob("*.*"):
            artifact = _load(path)
            if (artifact.get("veto") or {}).get("active"):
                raise ValueError(f"存在阻断 Freeze 的 Active Veto: {artifact['veto'].get('rule_id')}")
    freeze = {
        "freeze_id": freeze_id,
        "idea_id": idea_id,
        "candidate_id": candidate["candidate_id"],
        "status": "running",
        "started_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "contract_hash": sr_state.sha256_file(Path(contract_path)),
        "candidate_hash": contract.get("candidate_hash"),
        "data_hash": contract.get("independent_data", {}).get("hash"),
        "code_hash": contract.get("code_hash"),
        "result_status": None,
    }
    freeze_dir = sr_state.idea_dir(project_root, idea_id) / "freeze"
    if (freeze_dir / f"{freeze_id}.yaml").exists():
        raise ValueError(f"Freeze ID {freeze_id} 不可复用")
    locked_contract = freeze_dir / f"{freeze_id}-contract.yaml"
    locked_contract.write_text(Path(contract_path).read_text(encoding="utf-8"), encoding="utf-8")
    (freeze_dir / f"{freeze_id}.yaml").write_text(dump_yaml(freeze), encoding="utf-8")
    case["counters"]["freeze_attempts"] = case.get("counters", {}).get("freeze_attempts", 0) + 1
    case["current_action"] = {"type": "freeze", "id": freeze_id, "status": "running"}
    sr_state.write_case(project_root, idea_id, case)
    sr_state.append_activity(project_root, idea_id, "freeze_began", f"{freeze_id} 开始（attempt #{case['counters']['freeze_attempts']}）")
    sr_state.sync_and_render(project_root)
    return freeze


def _load(path: Path):
    import json
    from sr_yaml import parse_yaml as py
    return json.loads(path.read_text(encoding="utf-8")) if path.suffix == ".json" else py(path.read_text(encoding="utf-8"))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", default=None)
    parser.add_argument("--idea", required=True)
    parser.add_argument("--freeze", required=True)
    parser.add_argument("--contract", required=True)
    parser.add_argument("--artifacts", default=None)
    args = parser.parse_args(argv)
    root = Path(args.project or Path.cwd()).resolve()
    try:
        freeze = begin_freeze(root, args.idea, args.freeze, args.contract, args.artifacts)
    except (ValueError, PermissionError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(f"OK: {freeze['freeze_id']} 已开始")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
