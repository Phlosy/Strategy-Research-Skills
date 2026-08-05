#!/usr/bin/env python3
"""Proposal lifecycle: add/list/accept/reject/defer/implement/supersede."""

from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

import sr_state
from sr_yaml import dump_yaml, parse_yaml


TRANSITIONS = {
    "pending_review": {"accepted", "rejected", "deferred", "superseded"},
    "deferred": {"accepted", "rejected", "superseded"},
    "accepted": {"implemented", "superseded"},
}


def _load(project_root, idea_id: str) -> list[dict]:
    path = sr_state.idea_dir(project_root, idea_id) / "proposals.yaml"
    return parse_yaml(path.read_text(encoding="utf-8")) or []


def _save(project_root, idea_id: str, proposals: list[dict]) -> None:
    (sr_state.idea_dir(project_root, idea_id) / "proposals.yaml").write_text(dump_yaml(proposals), encoding="utf-8")


def add(project_root, idea_id: str, content: str, source: str = "user", related_action_id=None) -> dict:
    case = sr_state.load_case(project_root, idea_id)
    sr_state.assert_writable(case)
    proposals = _load(project_root, idea_id)
    number = max((int(p["proposal_id"].split("-")[-1]) for p in proposals), default=0) + 1
    proposal = {
        "proposal_id": f"PROPOSAL-{number:03d}",
        "idea_id": idea_id,
        "content": content,
        "submitted_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": source,
        "status": "pending_review",
        "related_action_id": related_action_id,
        "decision_reason": None,
        "implemented_by": None,
    }
    proposals.append(proposal)
    _save(project_root, idea_id, proposals)
    sr_state.append_activity(project_root, idea_id, "proposal_added", f"{proposal['proposal_id']}: {content[:80]}")
    sr_state.sync_and_render(project_root)
    return proposal


def transition(project_root, idea_id: str, proposal_id: str, to: str, reason: str | None = None, implemented_by: str | None = None) -> dict:
    case = sr_state.load_case(project_root, idea_id)
    sr_state.assert_writable(case)
    proposals = _load(project_root, idea_id)
    proposal = next((p for p in proposals if p["proposal_id"] == proposal_id), None)
    if proposal is None:
        raise ValueError(f"unknown proposal {proposal_id}")
    if to not in TRANSITIONS.get(proposal["status"], []):
        raise ValueError(f"非法 Proposal 迁移 {proposal['status']} -> {to}")
    proposal["status"] = to
    proposal["decision_reason"] = reason
    if to == "implemented":
        if not implemented_by:
            raise ValueError("implemented 必须关联 implemented_by Action ID")
        proposal["implemented_by"] = implemented_by
    _save(project_root, idea_id, proposals)
    sr_state.append_activity(project_root, idea_id, f"proposal_{to}", f"{proposal_id} -> {to}")
    sr_state.sync_and_render(project_root)
    return proposal


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", default=None)
    parser.add_argument("--idea", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("add"); p.add_argument("--content", required=True); p.add_argument("--source", default="user"); p.add_argument("--related-action", default=None)
    for name in ("accept", "reject", "defer", "supersede", "implement"):
        sub.add_parser(name).add_argument("--proposal", required=True)
    sub.add_parser("list")
    args = parser.parse_args(argv)
    root = Path(args.project or Path.cwd()).resolve()
    try:
        if args.command == "add":
            proposal = add(root, args.idea, args.content, args.source, args.related_action)
            print(f"OK: {proposal['proposal_id']} ({proposal['status']})")
            return 0
        if args.command == "list":
            for proposal in _load(root, args.idea):
                print(proposal["proposal_id"], proposal["status"], proposal["content"][:60])
            return 0
        mapping = {"accept": "accepted", "reject": "rejected", "defer": "deferred", "supersede": "superseded", "implement": "implemented"}
        proposal = transition(root, args.idea, args.proposal, mapping[args.command])
        print(f"OK: {proposal['proposal_id']} -> {proposal['status']}")
        return 0
    except (ValueError, PermissionError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
