#!/usr/bin/env python3
"""Build per-role isolated input packets with sliced views, permissions, and hashes."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import load_market_pack
from sr_yaml import dump_yaml, parse_yaml


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def load_manifest() -> dict:
    path = Path(__file__).resolve().parents[1] / "references" / "role-source-manifest.json"
    return json.loads(path.read_text(encoding="utf-8"))["roles"]


def slice_ledger(ledger_path, view: dict) -> list[dict]:
    kinds = view.get("evidence_kinds") or []
    statuses = view.get("statuses") or []
    keywords = view.get("claim_keywords") or []
    selected = []
    for line in Path(ledger_path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        record = json.loads(line)
        if kinds and record.get("evidence_kind") not in kinds:
            continue
        if statuses and record.get("status") not in statuses:
            continue
        if keywords and not any(keyword in record.get("claim", "") for keyword in keywords):
            continue
        selected.append(record)
    return selected


def build_facts(case: dict, view: dict) -> dict:
    facts = {
        "idea_id": case.get("idea_id"),
        "title": case.get("title"),
        "objective": case.get("objective"),
        "core_hypothesis": case.get("core_hypothesis"),
        "scope": case.get("scope"),
        "success_conditions": case.get("success_conditions"),
        "mandatory_questions": case.get("mandatory_questions"),
        "main_open_question": case.get("main_open_question"),
    }
    if view.get("see_returns"):
        facts["current_conclusion"] = case.get("current_conclusion")
        facts["current_candidate"] = case.get("current_candidate")
        facts["counters"] = case.get("counters")
    else:
        facts["current_conclusion"] = "not-disclosed"
        facts["current_candidate"] = "not-disclosed"
    return facts


def write_packet(out_dir, role_id, config, case_text, ledger_path, pack_text, assignment_text, market, isolation_mode) -> Path:
    role_dir = out_dir / role_id
    role_dir.mkdir(parents=True, exist_ok=True)
    view = config.get("view", {})
    case = parse_yaml(case_text)
    facts = build_facts(case, view)
    facts_text = json.dumps(facts, ensure_ascii=False, indent=2)
    slice_text = "".join(
        json.dumps(record, ensure_ascii=False) + "\n" for record in slice_ledger(ledger_path, view)
    )
    tools = {
        "allowed_tools": config.get("allowed_tools", []),
        "denied_tools": config.get("denied_tools", []),
        "allowed_paths": config.get("allowed_paths", []),
        "denied_paths": config.get("denied_paths", []),
    }
    tools_text = dump_yaml(tools)
    pack_text = dump_yaml(load_market_pack.load_market_pack(market))
    schema_text = Path(__file__).resolve().parents[1] / config["artifact_schema"]
    schema = schema_text.read_text(encoding="utf-8")
    hashes = {
        "case_sha256": sha256_text(case_text),
        "evidence_ledger_sha256": sha256_text(Path(ledger_path).read_text(encoding="utf-8")),
        "market_pack_sha256": sha256_text(pack_text),
        "assignment_sha256": sha256_text(assignment_text),
        "manifest_sha256": sha256_text(json.dumps(config, ensure_ascii=False)),
    }
    hashes_text = dump_yaml(hashes)
    (role_dir / "facts.json").write_text(facts_text, encoding="utf-8")
    (role_dir / "evidence-slice.jsonl").write_text(slice_text, encoding="utf-8")
    (role_dir / "allowed-tools.yaml").write_text(tools_text, encoding="utf-8")
    (role_dir / "market-pack-context.yaml").write_text(pack_text, encoding="utf-8")
    (role_dir / "required-output-schema.yaml").write_text(schema, encoding="utf-8")
    (role_dir / "input-hashes.yaml").write_text(hashes_text, encoding="utf-8")
    artifact_type = json.loads(schema).get("artifact_type", "artifact")
    task = f"""# 角色任务：{config.get('display_name')}（{role_id}）

action: {market} 场景下的角色产物
required_artifact: {artifact_type}

你只拥有本目录中的输入（facts.json / evidence-slice.jsonl / market-pack-context.yaml / input-hashes.yaml）。
不得读取其他角色目录或共享草稿；不得调用 allowed-tools.yaml 之外的工具或路径。
必须产出 {artifact_type}，并写入项目 {config.get('required_artifact')} 对应位置。

执行模式：{isolation_mode}
"""
    (role_dir / "task.md").write_text(task, encoding="utf-8")
    packet = {
        "role_id": role_id,
        "display_name": config.get("display_name"),
        "action_id": "ROLE-ROUND-1",
        "isolation_mode": isolation_mode,
        "packet_hash": None,
        "assigned_inputs": [
            "facts.json",
            "evidence-slice.jsonl",
            "allowed-tools.yaml",
            "market-pack-context.yaml",
            "required-output-schema.yaml",
            "input-hashes.yaml",
            "task.md",
        ],
    }
    hashes_text_for_packet = sha256_text(
        facts_text + slice_text + tools_text + pack_text + schema + hashes_text + task
    )
    packet["packet_hash"] = hashes_text_for_packet
    packet["created_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    (role_dir / "packet.yaml").write_text(dump_yaml(packet), encoding="utf-8")
    return role_dir


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", required=True, help="idea case.yaml 路径")
    parser.add_argument("--ledger", required=True, help="idea evidence-ledger.jsonl 路径")
    parser.add_argument("--assignment", required=True, help="role assignment yaml 路径")
    parser.add_argument("--market", default="crypto")
    parser.add_argument("--out", required=True)
    parser.add_argument("--isolation", default="isolated", choices=("isolated", "sequential-fallback"))
    args = parser.parse_args(argv)
    manifest = load_manifest()
    assignment = parse_yaml(Path(args.assignment).read_text(encoding="utf-8"))
    role_assignment = assignment.get("role_assignment") or {}
    role_ids = []
    for key in ("owner", "challenger", "verifier"):
        if role_assignment.get(key):
            role_ids.append(role_assignment[key])
    role_ids.extend(role_assignment.get("signatories") or [])
    role_ids = list(dict.fromkeys(role_ids))
    case_text = Path(args.case).read_text(encoding="utf-8")
    assignment_text = Path(args.assignment).read_text(encoding="utf-8")
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    created = []
    for role_id in role_ids:
        config = manifest.get(role_id)
        if config is None:
            print(f"ERROR: manifest 中不存在角色 {role_id}", file=sys.stderr)
            return 1
        created.append(
            write_packet(
                out_dir,
                role_id,
                config,
                case_text,
                Path(args.ledger),
                None,
                assignment_text,
                args.market,
                args.isolation,
            )
        )
    disclosure = (
        "isolated" if args.isolation == "isolated"
        else "single-context committee simulation：角色共享上下文，不构成独立专家意见，角色数量不等于独立证据数量"
    )
    (out_dir / "README.md").write_text(
        f"角色输入包：每个目录只包含该角色裁剪后的输入视图。\n"
        f"隔离披露：{disclosure}\n"
        f"角色之间不得互读目录；工具与路径按 allowed-tools.yaml 校验。\n",
        encoding="utf-8",
    )
    for role_dir in created:
        print(f"created: {role_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
