#!/usr/bin/env python3
"""Restricted YAML subset parser/dumper for SR project files (stdlib only).

Supports block mappings, nested mappings, block sequences of scalars or
single-line mapping items, comments, and plain/quoted scalars. It is not a
full YAML implementation; documents must stay within this subset.
"""

from __future__ import annotations

import json


def _strip_comment(content: str) -> str:
    in_single = in_double = False
    for index, char in enumerate(content):
        if char == "'" and not in_double:
            in_single = not in_single
        elif char == '"' and not in_single:
            in_double = not in_double
        elif char == "#" and not in_single and not in_double and (index == 0 or content[index - 1] in " \t"):
            return content[:index].rstrip()
    return content.rstrip()


def _scalar(value: str):
    value = value.strip()
    if value in ("null", "Null", "NULL", "~", ""):
        return None
    if value == "[]":
        return []
    if value == "{}":
        return {}
    if value.startswith("[") and value.endswith("]"):
        inner = value[1:-1].strip()
        if not inner:
            return []
        return [_scalar(item.strip().strip("'\"")) for item in inner.split(",")]
    if value in ("true", "True", "TRUE"):
        return True
    if value in ("false", "False", "FALSE"):
        return False
    if (value.startswith('"') and value.endswith('"')) or (
        value.startswith("'") and value.endswith("'")
    ):
        return value[1:-1]
    try:
        return int(value)
    except ValueError:
        return value


def _fmt(value) -> str:
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, int):
        return str(value)
    text = str(value)
    if (
        not text
        or text in ("true", "false", "null", "~")
        or text.startswith(("-", " ", "'", '"'))
        or ":" in text
        or "#" in text
    ):
        return json.dumps(text, ensure_ascii=False)
    return text


def _parse_block(lines, index, indent):
    if index >= len(lines) or lines[index][0] < indent:
        return None, index
    if lines[index][0] > indent:
        raise ValueError(f"unexpected indentation at line {index + 1}")
    if lines[index][1].startswith("- "):
        return _parse_sequence(lines, index, indent)
    return _parse_mapping(lines, index, indent)


def _parse_sequence(lines, index, indent):
    items = []
    while index < len(lines) and lines[index][0] == indent and lines[index][1].startswith("- "):
        rest = lines[index][1][2:].strip()
        index += 1
        deeper = index < len(lines) and lines[index][0] > indent
        if ":" in rest:
            key, _, value = rest.partition(":")
            key = key.strip()
            value = value.strip()
            if not value:
                if deeper:
                    item_value, index = _parse_block(lines, index, lines[index][0])
                    items.append({key: item_value})
                else:
                    items.append({key: None})
            else:
                item = {key: _scalar(value)}
                if deeper:
                    continuation, index = _parse_block(lines, index, lines[index][0])
                    if isinstance(continuation, dict):
                        item.update(continuation)
                    elif continuation is not None:
                        raise ValueError("unexpected list item continuation")
                items.append(item)
        elif deeper:
            item_value, index = _parse_block(lines, index, lines[index][0])
            items.append(item_value)
        else:
            items.append(_scalar(rest) if rest else None)
    return items, index


def _parse_mapping(lines, index, indent):
    obj = {}
    while (
        index < len(lines)
        and lines[index][0] == indent
        and not lines[index][1].startswith("- ")
    ):
        content = lines[index][1]
        if ":" not in content:
            raise ValueError(f"expected key: value, got {content!r} at line {index + 1}")
        key, _, value = content.partition(":")
        key = key.strip()
        value = value.strip()
        index += 1
        if value:
            obj[key] = _scalar(value)
        else:
            deeper = index < len(lines) and lines[index][0] > indent
            if deeper:
                obj[key], index = _parse_block(lines, index, lines[index][0])
            else:
                obj[key] = None
    return obj, index


def parse_yaml(text: str):
    lines = []
    for raw in text.splitlines():
        line = raw.rstrip()
        if not line.strip() or line.strip().startswith("#"):
            continue
        stripped = line.lstrip(" ")
        lines.append((len(line) - len(stripped), _strip_comment(stripped)))
    if not lines:
        return {}
    value, _ = _parse_block(lines, 0, lines[0][0])
    return value if value is not None else {}


def _emit_mapping(obj, prefix, out):
    for key, value in obj.items():
        if isinstance(value, dict):
            if value:
                out.append(f"{prefix}{key}:")
                _emit_mapping(value, prefix + "  ", out)
            else:
                out.append(f"{prefix}{key}: {{}}")
        elif isinstance(value, list):
            if value:
                out.append(f"{prefix}{key}:")
                _emit_sequence(value, prefix + "  ", out)
            else:
                out.append(f"{prefix}{key}: []")
        else:
            out.append(f"{prefix}{key}: {_fmt(value)}")


def _emit_sequence(items, prefix, out):
    for item in items:
        if isinstance(item, dict):
            if not item:
                out.append(f"{prefix}- {{}}")
                continue
            first = True
            for key, value in item.items():
                if first:
                    if isinstance(value, dict) and value:
                        out.append(f"{prefix}- {key}:")
                        _emit_mapping(value, prefix + "    ", out)
                    elif isinstance(value, list) and value:
                        out.append(f"{prefix}- {key}:")
                        _emit_sequence(value, prefix + "    ", out)
                    else:
                        out.append(f"{prefix}- {key}: {_fmt(value)}")
                    first = False
                else:
                    if isinstance(value, dict) and value:
                        out.append(f"{prefix}  {key}:")
                        _emit_mapping(value, prefix + "    ", out)
                    elif isinstance(value, list) and value:
                        out.append(f"{prefix}  {key}:")
                        _emit_sequence(value, prefix + "    ", out)
                    else:
                        out.append(f"{prefix}  {key}: {_fmt(value)}")
        else:
            out.append(f"{prefix}- {_fmt(item)}")


def dump_yaml(value) -> str:
    out = []
    if isinstance(value, dict):
        _emit_mapping(value, "", out)
    else:
        _emit_sequence(value, "", out) if isinstance(value, list) else out.append(_fmt(value))
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    import sys

    text = sys.stdin.read()
    data = parse_yaml(text)
    sys.stdout.write(dump_yaml(data))
