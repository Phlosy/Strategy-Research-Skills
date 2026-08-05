#!/usr/bin/env python3
"""Promote a Candidate only when all gates pass (case, order, action, artifacts, signoffs, veto, hashes)."""

from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

import action_manager
import sr_state
import validate_case
import validate_role_signoffs
import validate_work_order
from sr_yaml import dump_yaml, parse_yaml


def promote(project_root, idea_id: str, work_id: str, candidate_id: str, artifacts_dir=None) -> dict:
    case = sr_state.load_case(project_root, idea_id)
    sr_state.assert_writable(case)
    idea = sr_state.idea_dir(project_root, idea_id)
    case_ok, case_errors = validate_case.validate_case(idea / "case.yaml")
    if not case_ok:
        raise ValueError(f"Case 校验失败: {case_errors}")
    work_path = idea / "work" / f"{work_id}.yaml"
    if not work_path.is_file():
        raise ValueError(f"缺少 Work Order 文件 {work_path}")
    order = parse_yaml(work_path.read_text(encoding="utf-8"))
    order_ok, order_errors = validate_work_order.validate_work_order(work_path)
    if not order_ok:
        raise ValueError(f"Work Order 校验失败: {order_errors}")
    action = None
    for candidate in action_manager.list_actions(project_root, idea_id):
        if (
            candidate.get("action_id") == work_id
            or candidate.get("action_id") == order.get("work_id")
            or (candidate.get("type") == "work" and candidate.get("question") == order.get("question"))
        ):
            action = candidate
    if action is None or action.get("status") != "completed":
        raise ValueError("promote 要求对应 Work Action 已完成")
    if action.get("result_status") != "supported":
        raise ValueError(f"Work 结果必须为 supported，实际 {action.get('result_status')}")
    if artifacts_dir:
        ok, errors = validate_role_signoffs.validate_signoffs(work_path, artifacts_dir)
        if not ok:
            raise ValueError(f"Sign-off/Veto 校验失败: {errors}")
        for path in Path(artifacts_dir).glob("*.*"):
            artifact = _load(path)
            if (artifact.get("veto") or {}).get("active"):
                raise ValueError(f"存在 Active Veto: {artifact['veto'].get('rule_id')}")
    data_hash = (order.get("data_contract") or {}).get("hash")
    if not data_hash:
        raise ValueError("Work Order 缺少 data_contract.hash")
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    candidate = {
        "candidate_id": candidate_id,
        "idea_id": idea_id,
        "work_id": work_id,
        "created_at": now,
        "status": "promoted",
        "data_hash": data_hash,
        "code_hash": order.get("code_hash"),
        "config_hash": order.get("config_hash"),
    }
    (idea / "candidates" / f"{candidate_id}.yaml").write_text(dump_yaml(candidate), encoding="utf-8")
    case["current_candidate"] = {"candidate_id": candidate_id, "status": "promoted"}
    case["maturity"] = "candidate"
    sr_state.write_case(project_root, idea_id, case)
    sr_state.append_activity(project_root, idea_id, "candidate_promoted", f"{candidate_id} 晋升（来自 {work_id}）")
    sr_state.sync_and_render(project_root)
    return candidate


def _load(path: Path):
    from sr_yaml import parse_yaml as py
    import json
    return json.loads(path.read_text(encoding="utf-8")) if path.suffix == ".json" else py(path.read_text(encoding="utf-8"))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", default=None)
    parser.add_argument("--idea", required=True)
    parser.add_argument("--work", required=True)
    parser.add_argument("--candidate", required=True)
    parser.add_argument("--artifacts", default=None)
    args = parser.parse_args(argv)
    root = Path(args.project or Path.cwd()).resolve()
    try:
        candidate = promote(root, args.idea, args.work, args.candidate, args.artifacts)
    except (ValueError, PermissionError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(f"OK: {candidate['candidate_id']} 已晋升")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
