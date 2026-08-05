#!/usr/bin/env python3
"""Shared state, write-protection and activity-log helpers for the unified SR skill."""

from __future__ import annotations

import hashlib
import re
from datetime import datetime, timezone
from pathlib import Path

import sr_project
import sync_registry
from sr_yaml import dump_yaml, parse_yaml


CLOSED_STATUSES = {"closed"}
WRITABLE_STATUSES = {"active", "paused", "blocked", "closure_proposed"}


def idea_dir(project_root, idea_id: str) -> Path:
    registry = parse_yaml(sr_project.registry_path(project_root).read_text(encoding="utf-8"))
    for entry in registry.get("ideas", []):
        if entry.get("idea_id") == idea_id:
            return Path(project_root) / entry["path"]
    raise ValueError(f"unknown idea {idea_id}")


def case_path(project_root, idea_id: str) -> Path:
    return idea_dir(project_root, idea_id) / "case.yaml"


def load_case(project_root, idea_id: str) -> dict:
    path = case_path(project_root, idea_id)
    return parse_yaml(path.read_text(encoding="utf-8"))


def hash_case(text: str) -> str:
    without_self = re.sub(r"(?m)^case_hash:.*\n?", "", text)
    return hashlib.sha256(without_self.encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def assert_writable(case: dict) -> None:
    status = (case.get("lifecycle") or {}).get("status")
    if status in CLOSED_STATUSES:
        raise PermissionError(
            f"Closed Idea {case.get('idea_id')} 只读：不得修改状态、产物或证据。"
            "如需继续研究，请创建新 Idea 并记录 parent/supersedes 关系。"
        )
    if status not in WRITABLE_STATUSES:
        raise ValueError(f"Idea {case.get('idea_id')} 状态 {status} 不允许写入")


def write_case(project_root, idea_id: str, case: dict, force: bool = False) -> str:
    if not force:
        assert_writable(case)
    text = dump_yaml(case)
    case["case_hash"] = hash_case(text)
    text = dump_yaml(case)
    case_path(project_root, idea_id).write_text(text, encoding="utf-8")
    return case["case_hash"]


def append_activity(project_root, idea_id: str, event_type: str, summary: str, related=None, previous_hash=None, new_hash=None) -> str:
    path = idea_dir(project_root, idea_id) / "activity-log.jsonl"
    events = [line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    number = len(events) + 1
    event_id = f"EVENT-{number:03d}"
    event = {
        "event_id": event_id,
        "idea_id": idea_id,
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "event_type": event_type,
        "summary": summary,
        "related_artifacts": related or [],
        "previous_case_hash": previous_hash,
        "new_case_hash": new_hash,
    }
    with path.open("a", encoding="utf-8") as handle:
        handle.write(dump_yaml(event))
    return event_id


def sync_and_render(project_root) -> None:
    sync_registry.main(["--project", str(project_root), "--render"])


def next_action_id(project_root, idea_id: str, prefix: str = "ACTION") -> str:
    actions_dir = idea_dir(project_root, idea_id) / "actions"
    actions_dir.mkdir(parents=True, exist_ok=True)
    used = {int(m.group(1)) for m in (re.fullmatch(r"(\d+)", p.stem.split("-")[-1]) for p in actions_dir.glob(f"{prefix}-*.yaml")) if m}
    return f"{prefix}-{max(used, default=0) + 1:03d}"
