#!/usr/bin/env python3
"""Validate a tool/path usage log against each role's permission manifest."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import tool_guard
from sr_yaml import parse_yaml


def validate_permission_log(log_path, packet_dir) -> tuple[bool, list[str]]:
    errors = []
    for line in Path(log_path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        entry = json.loads(line)
        role = entry.get("role_id")
        config_path = Path(packet_dir) / role / "allowed-tools.yaml"
        if not config_path.is_file():
            errors.append(f"{role}: 缺少 allowed-tools.yaml")
            continue
        config = parse_yaml(config_path.read_text(encoding="utf-8"))
        ok, message = tool_guard.check_permission(config, entry.get("tool", ""), entry.get("path"))
        if not ok:
            errors.append(f"{role}: {entry.get('tool')} -> {message}")
    return (len(errors) == 0), errors


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log")
    parser.add_argument("--packets", required=True)
    args = parser.parse_args(argv)
    ok, errors = validate_permission_log(args.log, args.packets)
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)
    if ok:
        print("OK: 工具与路径权限记录全部合规")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
