#!/usr/bin/env python3
"""Validate the project Registry: paths, uniqueness, active idea, md/yaml sync."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import render_registry
import sr_project
from sr_yaml import parse_yaml


def validate_registry(registry_path) -> tuple[bool, list[str]]:
    registry = parse_yaml(Path(registry_path).read_text(encoding="utf-8"))
    errors = []
    if registry.get("registry_version") != 1:
        errors.append("registry_version 必须为 1")
    ideas = registry.get("ideas", [])
    ids = [idea.get("idea_id") for idea in ideas]
    if len(ids) != len(set(ids)):
        errors.append("idea_id 必须唯一")
    active = registry.get("active_idea_id")
    if active is not None and active not in ids:
        errors.append(f"active_idea_id {active} 不存在于 ideas")
    registry_root = Path(registry_path).parent
    if registry_root.name == "strategy-research" and registry_root.parent.name == "Docs":
        root = registry_root.parent.parent
    else:
        root = Path.cwd()
    for idea in ideas:
        path = Path(idea.get("path", ""))
        if not path.is_absolute() and not path.parts or path.parts[0] not in ("Docs",):
            errors.append(f"{idea.get('idea_id')}: path 必须在 Docs/strategy-research 下")
        idea_dir = root / path if not path.is_absolute() else path
        if not (idea_dir / "case.yaml").is_file():
            errors.append(f"{idea.get('idea_id')}: case.yaml 缺失")
    md_path = Path(registry_path).with_name("registry.md")
    if md_path.is_file():
        rendered = render_registry.render_markdown(registry)
        if md_path.read_text(encoding="utf-8") != rendered:
            errors.append("registry.md 与 registry.yaml 不同步")
    return (len(errors) == 0), errors


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("registry", nargs="?", help="registry.yaml 路径")
    args = parser.parse_args(argv)
    registry_path = Path(args.registry) if args.registry else None
    if registry_path is None:
        registry_path = sr_project.registry_path(sr_project.find_project_root())
    ok, errors = validate_registry(registry_path)
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)
    if ok:
        print("OK: Registry 有效")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
