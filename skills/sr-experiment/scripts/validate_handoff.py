#!/usr/bin/env python3
"""Validate that a child artifact references every open item from its parent."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


DEFAULT_PATTERNS = ("DISSENT-[A-Za-z0-9_-]+", r"EV-\d+")
PARENT_HASH_KEYS = ("parent_sha256", "champion_sha256", "candidate_sha256")
PLACEHOLDER_HINTS = ("replace_me", "yyyy", "xxx", "todo", "null", "none", "~")


def _blank(value) -> bool:
    if value is None:
        return True
    text = str(value).strip().lower()
    if text in ("", "null", "none", "~"):
        return True
    return any(hint in text for hint in PLACEHOLDER_HINTS)


def parse_frontmatter(text: str):
    match = re.match(r"^---\n(.*?)\n---", text, re.DOTALL)
    if not match:
        return None
    data: dict = {}
    for raw in match.group(1).splitlines():
        line = raw.rstrip()
        if not line.strip() or line.strip().startswith("#"):
            continue
        if ":" not in line:
            return None
        key, _, value = line.partition(":")
        if value.strip():
            data[key.strip()] = value.strip().split("#", 1)[0].strip()
    return data


def validate_handoff(parent, child, patterns=DEFAULT_PATTERNS) -> tuple[bool, list[str]]:
    parent_text = Path(parent).read_text(encoding="utf-8")
    child_text = Path(child).read_text(encoding="utf-8")
    tokens = set()
    for pattern in patterns:
        tokens.update(re.findall(pattern, parent_text))
    messages = []
    if not tokens:
        messages.append("父文档没有可校验的开放项（DISSENT/EV 等），交接完整性视为通过")
        return True, messages
    missing = sorted(token for token in tokens if token not in child_text)
    if missing:
        messages.append(f"子工件未引用父文档开放项: {', '.join(missing)}")
        return False, messages
    messages.append(f"父文档开放项全部被引用（{len(tokens)} 项）")
    fm = parse_frontmatter(child_text)
    if fm is not None and not any(not _blank(fm.get(key)) for key in PARENT_HASH_KEYS):
        messages.append("子工件未记录父/基工件 SHA-256")
        return False, messages
    return True, messages


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent")
    parser.add_argument("child")
    parser.add_argument("--patterns", default=",".join(DEFAULT_PATTERNS))
    args = parser.parse_args(argv)
    ok, messages = validate_handoff(args.parent, args.child, tuple(args.patterns.split(",")))
    for message in messages:
        print(message)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
