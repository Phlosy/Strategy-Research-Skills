#!/usr/bin/env python3
"""Render a unified Checkpoint (YAML + Markdown) with stable-ID numbered options."""

from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

import action_manager
import evaluate_completion
import sr_project
import sr_state
from sr_yaml import dump_yaml, parse_yaml


CN = ("一", "二", "三", "四", "五")


def build_checkpoint(project_root, idea_id: str) -> dict:
    case = sr_state.load_case(project_root, idea_id)
    registry = parse_yaml(sr_project.registry_path(project_root).read_text(encoding="utf-8"))
    entry = next((e for e in registry.get("ideas", []) if e.get("idea_id") == idea_id), {})
    proposals = parse_yaml((sr_state.idea_dir(project_root, idea_id) / "proposals.yaml").read_text(encoding="utf-8")) or []
    actions = action_manager.list_actions(project_root, idea_id)
    last_action = actions[-1] if actions else None
    evaluation = evaluate_completion.evaluate_completion(project_root, idea_id)
    options = []
    if last_action and last_action.get("status") in ("completed", "awaiting_discussion"):
        options.append(("one", "review_action", last_action["action_id"], "回顾刚完成动作"))
    pending = [p for p in proposals if p.get("status") in ("pending_review", "deferred")]
    if pending:
        options.append(("two", "review_proposal", pending[0]["proposal_id"], "讨论待处理提案"))
    if evaluation.get("closure_recommended"):
        options.append(("three", "review_closure", idea_id, f"确认关闭（{evaluation.get('proposed_result')}）"))
    else:
        options.append(("three", "plan_action", "ACTION-next", "创建下一个 Research/Work"))
    options.append(("four", "switch_idea", idea_id, "切换/查看其他 Idea"))
    options.append(("five", "pause_or_close", idea_id, "暂停或提出关闭"))
    checkpoint = {
        "checkpoint": {
            "active_idea": {"id": idea_id, "title": case.get("title")},
            "just_completed": None if last_action is None else {
                "type": last_action.get("type"), "id": last_action.get("action_id"), "status": last_action.get("status")
            },
            "conclusion": case.get("current_conclusion"),
            "evidence_added": [],
            "artifacts_created": [],
            "active_vetoes": [],
            "pending_proposals": [p.get("proposal_id") for p in proposals if p.get("status") in ("pending_review", "deferred")],
            "pending_decisions": case.get("pending_decisions") or [],
            "lifecycle": {"status": (case.get("lifecycle") or {}).get("status"), "maturity": case.get("maturity")},
            "termination_check": evaluation,
            "recommended_next_action": case.get("recommended_next_action"),
            "numbered_options": [{"option": key, "action": action, "stable_target_id": target, "hint": hint} for key, action, target, hint in options],
            "option_map": {key: {"action": action, "stable_target_id": target} for key, action, target, hint in options},
            "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
    }
    return checkpoint


def render_markdown(checkpoint: dict) -> str:
    c = checkpoint["checkpoint"]
    lines = ["# Checkpoint", ""]
    lines.append(f"- Active Idea: {c['active_idea']['id']}（{c['active_idea']['title']}）")
    lines.append(f"- 刚完成: {c['just_completed']}")
    lines.append(f"- 生命周期: {c['lifecycle']}")
    lines.append(f"- 终止检查: {c['termination_check']['closure_recommended']}（{c['termination_check'].get('proposed_result')}）")
    lines.append("")
    lines.append("请回复数字选择下一步：")
    for index, option in enumerate(c["numbered_options"], start=1):
        label = CN[index - 1] if index <= len(CN) else str(index)
        lines.append(f"{label}、{option['action']}（{option['stable_target_id']}）：{option['hint']}")
    lines.append("")
    lines.append("编号只用于本次展示，永久标识始终是 stable_target_id。")
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", default=None)
    parser.add_argument("--idea", required=True)
    parser.add_argument("--out-dir", default=None)
    args = parser.parse_args(argv)
    root = Path(args.project or Path.cwd()).resolve()
    checkpoint = build_checkpoint(root, args.idea)
    out_dir = Path(args.out_dir) if args.out_dir else sr_state.idea_dir(root, args.idea) / "artifacts"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "checkpoint.yaml").write_text(dump_yaml(checkpoint), encoding="utf-8")
    (out_dir / "checkpoint.md").write_text(render_markdown(checkpoint), encoding="utf-8")
    print(render_markdown(checkpoint), end="")
    print(f"OK: checkpoint 写入 {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
