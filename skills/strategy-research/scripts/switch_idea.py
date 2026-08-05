#!/usr/bin/env python3
"""Switch the active Strategy Idea in the project Registry."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import sr_project
from sr_yaml import dump_yaml, parse_yaml


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", default=None)
    parser.add_argument("idea_id")
    args = parser.parse_args(argv)
    root = Path(args.project or Path.cwd()).resolve()
    registry_path = sr_project.registry_path(root)
    if not registry_path.is_file():
        print("ERROR: Registry 不存在", file=sys.stderr)
        return 1
    registry = parse_yaml(registry_path.read_text(encoding="utf-8"))
    ids = {idea["idea_id"] for idea in registry.get("ideas", [])}
    if args.idea_id not in ids:
        print(f"ERROR: 未知 Idea {args.idea_id}", file=sys.stderr)
        return 1
    registry["active_idea_id"] = args.idea_id
    registry_path.write_text(dump_yaml(registry), encoding="utf-8")
    (sr_project.active_idea_path(root)).write_text(
        dump_yaml({"active_idea_id": args.idea_id}), encoding="utf-8"
    )
    print(f"OK: Active Idea 切换为 {args.idea_id}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
