#!/usr/bin/env python3
"""Evaluate termination conditions from Case counters, actions, questions and signoffs."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import sr_state
from sr_yaml import parse_yaml


def _load_artifact(path: Path):
    return json.loads(path.read_text(encoding="utf-8")) if path.suffix == ".json" else parse_yaml(path.read_text(encoding="utf-8"))


def evaluate_completion(project_root, idea_id: str, artifacts_dir=None) -> dict:
    case = sr_state.load_case(project_root, idea_id)
    lifecycle = case.get("lifecycle") or {}
    counters = case.get("counters") or {}
    stop_rules = case.get("stop_rules") or {}
    hard_triggers = []
    if lifecycle.get("status") == "blocked":
        return {
            "continue_allowed": False,
            "closure_recommended": False,
            "proposed_result": None,
            "hard_triggers": ["blocked"],
            "unresolved_questions": [],
            "reason": "Idea 处于 blocked（暂停）状态",
            "evidence_ids": [],
        }
    for key, field in (
        ("research_actions", "max_research_actions"),
        ("work_actions", "max_work_actions"),
        ("freeze_attempts", "max_freeze_attempts"),
        ("consecutive_no_progress", "no_progress_limit"),
    ):
        if stop_rules.get(field) and counters.get(key, 0) >= stop_rules[field]:
            hard_triggers.append(f"{key} >= {field}")
    questions = case.get("mandatory_questions") or []
    unresolved = [q.get("question_id") for q in questions if q.get("status") != "resolved"]
    vetoes, signoffs = [], []
    if artifacts_dir:
        for path in Path(artifacts_dir).glob("*.*"):
            artifact = _load_artifact(path)
            veto = artifact.get("veto") or {}
            if veto.get("active"):
                vetoes.append(veto)
            signoff = artifact.get("signoff") or {}
            if signoff:
                signoffs.append(signoff)
    freeze_actions = [
        a for a in _actions(project_root, idea_id) if a.get("type") == "freeze" and a.get("status") == "completed"
    ]
    freeze_records = []
    freeze_dir = sr_state.idea_dir(project_root, idea_id) / "freeze"
    for path in sorted(freeze_dir.glob("FREEZE-*.yaml")):
        if path.name.endswith("-contract.yaml"):
            continue
        freeze_records.append(parse_yaml(path.read_text(encoding="utf-8")))
    freeze_ok = (
        (bool(freeze_actions) and all(a.get("result_status") == "frozen" for a in freeze_actions))
        or (bool(freeze_records) and all(r.get("status") == "completed" and r.get("result_status") == "frozen" for r in freeze_records))
    )
    closure_recommended = False
    proposed_result = None
    reason = []
    if hard_triggers:
        closure_recommended = True
        proposed_result = "exhausted"
        reason.append("达到停止规则上限：" + "，".join(hard_triggers))
    elif vetoes:
        closure_recommended = False
        reason.append(f"存在 {len(vetoes)} 个 Active Veto，继续前必须修复或覆盖")
    elif freeze_ok and not unresolved and lifecycle.get("status") != "closure_proposed":
        closure_recommended = True
        proposed_result = "frozen"
        reason.append("Freeze 有效通过且无未解决必答问题")
    if lifecycle.get("status") == "closure_proposed":
        closure_recommended = True
        proposed_result = lifecycle.get("closure_result")
        reason.append("已提出 Closure，等待用户确认")
    if not closure_recommended and not hard_triggers:
        reason.append("仍存在重要、明确、可回答且未超过预算的问题" if unresolved else "暂无终止信号")
    return {
        "continue_allowed": not (hard_triggers or lifecycle.get("status") == "closure_proposed"),
        "closure_recommended": closure_recommended,
        "proposed_result": proposed_result,
        "hard_triggers": hard_triggers,
        "unresolved_questions": unresolved,
        "reason": "；".join(reason) or "无",
        "evidence_ids": [v.get("evidence_ids", []) for v in vetoes],
    }


def _actions(project_root, idea_id: str) -> list[dict]:
    actions = []
    for path in sorted((sr_state.idea_dir(project_root, idea_id) / "actions").glob("*.yaml")):
        actions.append(parse_yaml(path.read_text(encoding="utf-8")))
    return actions


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", default=None)
    parser.add_argument("--idea", required=True)
    parser.add_argument("--artifacts", default=None)
    args = parser.parse_args(argv)
    root = Path(args.project or Path.cwd()).resolve()
    result = evaluate_completion(root, args.idea, args.artifacts)
    for key, value in result.items():
        print(f"{key}: {value}")
    return 0 if result["continue_allowed"] or not result["closure_recommended"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
