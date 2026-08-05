#!/usr/bin/env python3
"""Create a new independent Strategy Idea in the project Registry."""

from __future__ import annotations

import argparse
import hashlib
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import sr_project
import render_registry
from sr_yaml import dump_yaml, parse_yaml


def slugify(title: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return slug or "idea"


def hash_case(text: str) -> str:
    without_self = re.sub(r"(?m)^case_hash:.*\n?", "", text)
    return hashlib.sha256(without_self.encode("utf-8")).hexdigest()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", default=None)
    parser.add_argument("--title", required=True)
    parser.add_argument("--summary", default="")
    parser.add_argument("--objective", default="")
    parser.add_argument("--set-active", action="store_true")
    parser.add_argument("--parent", default=None, help="来源 Idea ID")
    parser.add_argument("--supersedes", action="store_true", help="记录新 Idea 取代 parent")
    parser.add_argument("--reopens", action="store_true", help="记录新 Idea 重新开启已关闭 parent")
    args = parser.parse_args(argv)
    root = Path(args.project or Path.cwd()).resolve()
    registry_path = sr_project.registry_path(root)
    if not registry_path.is_file():
        print("ERROR: Registry 不存在，先运行 init_registry.py", file=sys.stderr)
        return 1
    registry = parse_yaml(registry_path.read_text(encoding="utf-8"))
    ideas = registry.get("ideas") or []
    used = {int(re.search(r"(\d+)$", idea["idea_id"]).group(1)) for idea in ideas}
    number = max(used, default=0) + 1
    idea_id = f"IDEA-{number:03d}"
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    idea_dir = sr_project.ideas_dir(root) / f"{idea_id}-{slugify(args.title)}"
    if idea_dir.exists():
        print(f"ERROR: 目录已存在 {idea_dir}", file=sys.stderr)
        return 1
    for sub in ("research", "work", "candidates", "freeze", "artifacts"):
        (idea_dir / sub).mkdir(parents=True, exist_ok=True)
        (idea_dir / sub / ".gitkeep").write_text("", encoding="utf-8")
    template = Path(__file__).resolve().parents[1] / "templates" / "strategy-case.yaml"
    case = parse_yaml(template.read_text(encoding="utf-8"))
    case["idea_id"] = idea_id
    case["title"] = args.title
    case["summary"] = args.summary or "待补充"
    case["objective"] = args.objective or "待澄清的研究目标"
    case["main_open_question"] = "澄清最小可证伪假设与研究范围"
    case["lifecycle"]["status"] = "active"
    case.pop("case_hash", None)
    text = dump_yaml(case)
    case["case_hash"] = hash_case(text)
    case_path = idea_dir / "case.yaml"
    case_path.write_text(dump_yaml(case), encoding="utf-8")
    (idea_dir / "evidence-ledger.jsonl").write_text("", encoding="utf-8")
    (idea_dir / "proposals.yaml").write_text(dump_yaml([]), encoding="utf-8")
    event = {
        "event_id": "EVENT-001",
        "idea_id": idea_id,
        "timestamp": now,
        "event_type": "idea_created",
        "summary": f"创建新想法：{args.title}",
        "related_artifacts": [str(case_path.relative_to(root))],
        "previous_case_hash": None,
        "new_case_hash": case["case_hash"],
    }
    (idea_dir / "activity-log.jsonl").write_text(
        "".join([__import__("json").dumps(event, ensure_ascii=False), "\n"]), encoding="utf-8"
    )
    entry = {
        "idea_id": idea_id,
        "title": args.title,
        "summary": case["summary"],
        "parent_idea_id": args.parent,
        "derived_from": args.parent,
        "supersedes": args.parent if args.supersedes else None,
        "reopens_as": args.parent if args.reopens else None,
        "created_at": now,
        "updated_at": now,
        "lifecycle_status": "active",
        "closure_result": None,
        "maturity": "idea",
        "objective": case["objective"],
        "expected_target": case["expected_target"],
        "current_conclusion": None,
        "current_action": {"type": "discuss", "id": None, "status": "idle"},
        "progress": {
            "mandatory_questions_resolved": 0,
            "mandatory_questions_total": 0,
            "research_actions_completed": 0,
            "work_actions_completed": 0,
            "freeze_attempts": 0,
        },
        "current_candidate_id": None,
        "main_open_question": case["main_open_question"],
        "next_recommended_action": {"type": "discuss", "reason": "初始讨论"},
        "blockers": [],
        "path": str(idea_dir.relative_to(root)),
        "case_hash": case["case_hash"],
    }
    ideas.append(entry)
    registry["ideas"] = ideas
    if args.set_active or not registry.get("active_idea_id"):
        registry["active_idea_id"] = idea_id
    registry_path.write_text(dump_yaml(registry), encoding="utf-8")
    (sr_project.active_idea_path(root)).write_text(
        dump_yaml({"active_idea_id": registry["active_idea_id"]}), encoding="utf-8"
    )
    render_registry.render(registry_path, root)
    print(f"OK: 创建 {idea_id} 于 {idea_dir.relative_to(root)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
