#!/usr/bin/env python3
"""Render registry.md (human-readable overview) from registry.yaml."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import sr_project
from sr_yaml import parse_yaml


CN_NUM = ("一", "二", "三", "四", "五", "六", "七", "八", "九", "十")


def option_label(index: int) -> str:
    return CN_NUM[index] if index < len(CN_NUM) else str(index + 1)


def render_markdown(registry: dict) -> str:
    ideas = registry.get("ideas", [])
    lines = ["# Strategy Idea Registry", ""]
    lines.append(
        "| 选项 | Idea ID | 想法 | 状态 | 成熟度 | 当前结论 | 当前任务 | 下一步 |"
    )
    lines.append("|---|---|---|---|---|---|---|---|")
    mapping = []
    for index, idea in enumerate(ideas):
        label = option_label(index)
        mapping.append(f"{label}={idea.get('idea_id')}")
        action = idea.get("current_action") or {}
        next_action = idea.get("next_recommended_action") or {}
        lines.append(
            "| {label} | {idea_id} | {title} | {status} | {maturity} | {conclusion} | {action} | {next} |".format(
                label=label,
                idea_id=idea.get("idea_id", ""),
                title=idea.get("title", ""),
                status=(idea.get("lifecycle_status") or "").title(),
                maturity=idea.get("maturity", ""),
                conclusion=idea.get("current_conclusion") or "暂无",
                action=f"{action.get('type','discuss')} {action.get('id') or ''}".strip() or "无",
                next=next_action.get("reason", "") or "无",
            )
        )
    lines.append("")
    lines.append("选项映射：" + "，".join(mapping))
    lines.append("")
    lines.append("选项只用于本次展示，永久标识始终是 Idea ID。")
    return "\n".join(lines) + "\n"


def render(registry_path, project_root=None) -> str:
    registry = parse_yaml(Path(registry_path).read_text(encoding="utf-8"))
    md = render_markdown(registry)
    out = Path(registry_path).with_name("registry.md")
    if project_root is not None:
        out = sr_project.registry_dir(project_root) / "registry.md"
    out.write_text(md, encoding="utf-8")
    return md


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("registry", nargs="?", help="registry.yaml 路径")
    args = parser.parse_args(argv)
    registry_path = Path(args.registry) if args.registry else None
    if registry_path is None or not registry_path.is_file():
        root = sr_project.find_project_root()
        registry_path = sr_project.registry_path(root)
    md = render(registry_path)
    print(md, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
