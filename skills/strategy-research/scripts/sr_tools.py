#!/usr/bin/env python3
"""Built-in tool permission guard: every role-scoped script call must pass here."""

from __future__ import annotations

import json
import copy
from datetime import datetime, timezone
from pathlib import Path

import tool_guard


def manifest() -> dict:
    path = Path(__file__).resolve().parents[1] / "references" / "role-source-manifest.json"
    return json.loads(path.read_text(encoding="utf-8"))["roles"]


def guard(role_id: str, tool: str, path: str | None = None, idea_dir: Path | None = None) -> None:
    config = manifest().get(role_id)
    if config is None:
        raise PermissionError(f"未知角色 {role_id}：无合法 Role Assignment 时拒绝调用 {tool}")
    if idea_dir is not None:
        config = copy.deepcopy(config)
        for key in ("allowed_paths", "denied_paths"):
            config[key] = [pattern.replace("{idea_dir}", str(idea_dir)) for pattern in config.get(key, [])]
    ok, message = tool_guard.check_permission(config, tool, path)
    if idea_dir is not None:
        log = idea_dir / "tools-audit.jsonl"
        with log.open("a", encoding="utf-8") as handle:
            handle.write(
                json.dumps(
                    {
                        "role_id": role_id,
                        "tool": tool,
                        "path": path,
                        "allowed": ok,
                        "reason": message,
                        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )
    if not ok:
        raise PermissionError(f"{role_id} 调用 {tool} 被拒绝：{message}")
