#!/usr/bin/env python3
"""Build per-role isolated input packs for SR Create role research (stdlib only)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROLES_WITH_RESEARCH = ("Sophia", "Marcus", "Quinn", "Maya", "Ethan", "Riley", "Nora", "Felix")


def load_manifest(path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))["roles"]


def write_pack(out_dir, role, config, case, brief, ledger) -> Path:
    role_dir = out_dir / role
    role_dir.mkdir(parents=True, exist_ok=True)
    required = "；".join(
        f"{concept}（{ '/'.join(markers[:2]) }…）"
        for concept, markers in config.get("required_concepts", {}).items()
    )
    kind = config.get("require_evidence_kind", "无")
    text = f"""# 隔离调研输入包：{role}｜{config.get('position', '')}

## 本轮共享只读输入

- Strategy Case：{case}
- Strategy Brief（如已生成）：{brief if brief else '无'}
- Evidence Ledger：{ledger}
- 角色职责与思考协议：`role-roster.md`（随 Skill 安装）

## 你的专属约束（来自 role-source-manifest.json）

- 来源范围：{config.get('source_scope', '未限定')}
- 强制要素（意见必须覆盖）：{required}
- 证据偏好：{kind}（如指定，则引用的证据中至少一条为该类型）

## 隔离规则

- 只读取上面列出的共享输入与本文件；不得读取其他角色的输入包或草稿。
- 完成调研后，将意见写入你自己的草稿文件并封存，不向其他角色分发。
- 外部事实必须先进入 Evidence Ledger 再引用；账本只追加，不修改其他角色记录。
"""
    (role_dir / "input.md").write_text(text, encoding="utf-8")
    return role_dir


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", required=True, help="Strategy Case 文档路径")
    parser.add_argument("--ledger", required=True, help="Evidence Ledger JSONL 路径")
    parser.add_argument("--brief", default=None, help="Strategy Brief 路径（可无）")
    parser.add_argument("--out", required=True, help="输出目录")
    parser.add_argument("--roles", default=",".join(ROLES_WITH_RESEARCH))
    parser.add_argument(
        "--manifest",
        default=str(Path(__file__).with_name("..") / "references" / "role-source-manifest.json"),
    )
    args = parser.parse_args(argv)
    manifest_path = Path(args.manifest)
    if not manifest_path.is_file():
        manifest_path = Path(__file__).resolve().parents[1] / "references" / "role-source-manifest.json"
    manifest = load_manifest(manifest_path)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    created = []
    for role in (name.strip() for name in args.roles.split(",") if name.strip()):
        if role not in manifest:
            print(f"ERROR: 未知角色 {role}", file=sys.stderr)
            return 1
        created.append(write_pack(out_dir, role, manifest[role], args.case, args.brief, args.ledger))
    (out_dir / "README.md").write_text(
        "逐角色隔离输入包：每个目录只包含该角色的专属输入。\n"
        "角色之间不得互读目录或草稿；账本共享但只追加。\n",
        encoding="utf-8",
    )
    for role_dir in created:
        print(f"created: {role_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
