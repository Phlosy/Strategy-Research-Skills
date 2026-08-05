#!/usr/bin/env python3
"""Protocol-level tool/path guard: check role permission, log usage, deny violations."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from sr_yaml import parse_yaml


def _matches(pattern: str, value: str) -> bool:
    return value.startswith(pattern) or pattern in value


def check_permission(config: dict, tool: str, path: str | None) -> tuple[bool, str]:
    allowed = config.get("allowed_tools", [])
    denied = config.get("denied_tools", [])
    if tool in denied:
        return False, f"tool {tool} 在 denied_tools 中"
    if allowed and tool not in allowed:
        return False, f"tool {tool} 不在 allowed_tools 中"
    if path:
        allowed_paths = config.get("allowed_paths", [])
        denied_paths = config.get("denied_paths", [])
        if any(_matches(pattern, path) for pattern in denied_paths):
            return False, f"path {path} 命中 denied_paths"
        if allowed_paths and not any(_matches(pattern, path) for pattern in allowed_paths):
            return False, f"path {path} 不在 allowed_paths 中"
    return True, "allowed"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--role", required=True)
    parser.add_argument("--tool", required=True)
    parser.add_argument("--path", default=None)
    parser.add_argument("--packet", required=True, help="角色包中的 allowed-tools.yaml")
    parser.add_argument("--log", default=None, help="追加调用日志（项目内 JSONL）")
    args = parser.parse_args(argv)
    config = parse_yaml(Path(args.packet).read_text(encoding="utf-8"))
    ok, message = check_permission(config, args.tool, args.path)
    entry = {
        "role_id": args.role,
        "tool": args.tool,
        "path": args.path,
        "allowed": ok,
        "reason": message,
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    if args.log:
        with open(args.log, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
    if not ok:
        print(f"DENIED: {message}", file=sys.stderr)
        return 1
    print(f"ALLOWED: {message}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
