#!/usr/bin/env python3
"""Initialize the project-level Strategy Idea Registry under Docs/strategy-research."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import render_registry
import sr_project
from sr_yaml import dump_yaml


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", default=None, help="项目根目录（默认当前目录）")
    args = parser.parse_args(argv)
    root = Path(args.project or Path.cwd()).resolve()
    registry_root = sr_project.registry_dir(root)
    if (sr_project.registry_path(root)).exists():
        print(f"ERROR: Registry 已存在: {sr_project.registry_path(root)}", file=sys.stderr)
        return 1
    templates = Path(__file__).resolve().parents[1] / "templates"
    registry_root.mkdir(parents=True, exist_ok=True)
    (registry_root / "ideas").mkdir(exist_ok=True)
    (sr_project.registry_path(root)).write_text(
        (templates / "registry.yaml").read_text(encoding="utf-8"), encoding="utf-8"
    )
    (sr_project.active_idea_path(root)).write_text(
        dump_yaml({"active_idea_id": None}), encoding="utf-8"
    )
    render_registry.render(sr_project.registry_path(root), root)
    print(f"OK: Registry 初始化于 {registry_root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
