#!/usr/bin/env python3
"""Atomic action lifecycle: plan/confirm/start/complete/invalidate/cancel/supersede/return-to-discussion."""

from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

import sr_project
import sr_state
from sr_yaml import dump_yaml, parse_yaml


TERMINAL_STATUSES = {"completed", "invalid", "cancelled", "superseded_before_execution"}
ACTIVE_STATUSES = {"planned", "awaiting_confirmation", "confirmed", "running"}
ACTION_TYPES = {"research", "work", "freeze", "discussion"}


def actions_dir(project_root, idea_id: str) -> Path:
    return sr_state.idea_dir(project_root, idea_id) / "actions"


def list_actions(project_root, idea_id: str) -> list[dict]:
    actions = []
    for path in sorted(actions_dir(project_root, idea_id).glob("*.yaml")):
        actions.append(parse_yaml(path.read_text(encoding="utf-8")))
    return actions


def load_action(project_root, idea_id: str, action_id: str) -> dict:
    path = actions_dir(project_root, idea_id) / f"{action_id}.yaml"
    if not path.is_file():
        raise ValueError(f"unknown action {action_id}")
    return parse_yaml(path.read_text(encoding="utf-8"))


def write_action(project_root, idea_id: str, action: dict) -> None:
    path = actions_dir(project_root, idea_id) / f"{action['action_id']}.yaml"
    action["updated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    path.write_text(dump_yaml(action), encoding="utf-8")


def _guard_single_active(project_root, idea_id: str) -> None:
    blocking = ACTIVE_STATUSES | {"awaiting_discussion"}
    open_actions = [a for a in list_actions(project_root, idea_id) if a.get("status") in blocking]
    if open_actions:
        raise ValueError(
            f"Idea {idea_id} 已有未结束 Action {open_actions[0]['action_id']}（{open_actions[0]['status']}）"
        )


def update_case_action(project_root, idea_id: str, action: dict) -> None:
    case = sr_state.load_case(project_root, idea_id)
    case["current_action"] = {
        "type": action.get("type"),
        "id": action.get("action_id"),
        "status": action.get("status"),
    }
    sr_state.write_case(project_root, idea_id, case)


def plan(project_root, idea_id: str, action_type: str, question: str) -> dict:
    if action_type not in ACTION_TYPES:
        raise ValueError(f"unknown action type {action_type}")
    case = sr_state.load_case(project_root, idea_id)
    sr_state.assert_writable(case)
    _guard_single_active(project_root, idea_id)
    action_id = sr_state.next_action_id(project_root, idea_id, "ACTION")
    action = {
        "action_id": action_id,
        "idea_id": idea_id,
        "type": action_type,
        "status": "planned",
        "question": question,
        "user_confirmed_at": None,
        "result_status": None,
        "related_artifacts": [],
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "updated_at": None,
    }
    write_action(project_root, idea_id, action)
    update_case_action(project_root, idea_id, action)
    sr_state.append_activity(project_root, idea_id, "action_planned", f"{action_id} ({action_type}) 已计划")
    sr_state.sync_and_render(project_root)
    return action


def _transition(project_root, idea_id: str, action_id: str, to: str, extra: dict | None = None) -> dict:
    action = load_action(project_root, idea_id, action_id)
    allowed = {
        "planned": {"awaiting_confirmation", "confirmed", "superseded_before_execution", "cancelled"},
        "awaiting_confirmation": {"confirmed", "cancelled", "superseded_before_execution"},
        "confirmed": {"running", "cancelled"},
        "running": {"completed", "invalid", "cancelled"},
        "completed": {"awaiting_discussion"},
    }
    if to not in allowed.get(action.get("status"), []):
        raise ValueError(f"非法 Action 迁移 {action.get('status')} -> {to}")
    action["status"] = to
    if extra:
        action.update(extra)
    write_action(project_root, idea_id, action)
    update_case_action(project_root, idea_id, action)
    sr_state.append_activity(project_root, idea_id, f"action_{to}", f"{action_id} -> {to}")
    sr_state.sync_and_render(project_root)
    return action


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", default=None)
    parser.add_argument("--idea", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("plan"); p.add_argument("--type", required=True); p.add_argument("--question", required=True)
    for name in ("confirm", "start", "complete", "invalidate", "cancel", "supersede", "return-to-discussion"):
        sub.add_parser(name).add_argument("--action", required=True)
    args = parser.parse_args(argv)
    root = Path(args.project or Path.cwd()).resolve()
    try:
        if args.command == "plan":
            action = plan(root, args.idea, args.type, args.question)
            print(f"OK: 已计划 {action['action_id']} (status=planned)")
            return 0
        mapping = {
            "confirm": "confirmed",
            "start": "running",
            "complete": "completed",
            "invalidate": "invalid",
            "cancel": "cancelled",
            "supersede": "superseded_before_execution",
        }
        if args.command == "return-to-discussion":
            action = load_action(root, args.idea, args.action)
            if action.get("status") not in ("completed", "awaiting_discussion"):
                raise ValueError("return-to-discussion 只允许在 completed/awaiting_discussion 之后")
            action["status"] = "completed"  # Discussion Review 完成后视为终态，允许规划下一个动作
            write_action(root, args.idea, action)
            case = sr_state.load_case(root, args.idea)
            case["current_action"] = {"type": "discuss", "id": None, "status": "idle"}
            sr_state.write_case(root, args.idea, case)
            sr_state.append_activity(root, args.idea, "action_returned_to_discussion", f"{args.action} 返回 Discussion")
            sr_state.sync_and_render(root)
            print(f"OK: {args.action} 返回 Discussion，current_action 已复位")
            return 0
        target = mapping[args.command]
        action = _transition(root, args.idea, args.action, target)
        print(f"OK: {args.action} -> {target}")
        return 0
    except (ValueError, PermissionError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
