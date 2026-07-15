#!/usr/bin/env python3
"""Validate the auditable structure and append-only property of an evidence ledger."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path
from urllib.parse import urlparse


STATUSES = {"verified-primary", "corroborated", "single-source", "disputed", "unverified"}
SOURCE_TYPES = {"primary", "secondary"}
EVIDENCE_KINDS = {"fact", "data"}
RECORD_FIELDS = {
    "evidence_id",
    "evidence_kind",
    "claim",
    "status",
    "decision_eligible",
    "critical",
    "sources",
    "notes",
}
SOURCE_FIELDS = {
    "title",
    "publisher",
    "published_at_or_version",
    "locator",
    "accessed_at",
    "source_type",
}
DATA_CONTEXT_FIELDS = {
    "provider",
    "market",
    "instrument",
    "time_range",
    "retrieved_at",
    "point_in_time_visibility",
    "snapshot_id",
}


def _missing_or_blank(mapping, fields):
    return sorted(
        field for field in fields if field not in mapping or mapping[field] in (None, "", [])
    )


def _validate_source(source, prefix):
    errors = []
    if not isinstance(source, dict):
        return [f"{prefix}: must be an object"]
    missing = _missing_or_blank(source, SOURCE_FIELDS)
    if missing:
        errors.append(f"{prefix}: missing fields: {', '.join(missing)}")
    if source.get("source_type") not in SOURCE_TYPES:
        errors.append(f"{prefix}: source_type must be primary or secondary")
    try:
        date.fromisoformat(str(source.get("accessed_at", "")))
    except ValueError:
        errors.append(f"{prefix}: accessed_at must be an ISO date (YYYY-MM-DD)")
    url = source.get("url")
    if not url and not source.get("local_path"):
        errors.append(f"{prefix}: url or local_path is required")
    if url:
        parsed = urlparse(str(url))
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            errors.append(f"{prefix}: url must be an absolute HTTP(S) URL")
    return errors


def _validate_sources(item, prefix):
    sources = item.get("sources")
    if not isinstance(sources, list) or not sources:
        return [], [f"{prefix}: sources must be a non-empty list"]
    errors = []
    for source_index, source in enumerate(sources, start=1):
        errors.extend(_validate_source(source, f"{prefix} source {source_index}"))
    return sources, errors


def _validate_data_context(item, prefix):
    if item.get("evidence_kind") != "data":
        return []
    data_context = item.get("data_context")
    if not isinstance(data_context, dict):
        return [f"{prefix}: data evidence requires a data_context object"]
    missing = _missing_or_blank(data_context, DATA_CONTEXT_FIELDS)
    if missing:
        return [f"{prefix}: data_context missing fields: {', '.join(missing)}"]
    return []


def _validate_status_semantics(item, sources, prefix):
    errors = []
    status = item.get("status")
    if status == "verified-primary" and not any(
        isinstance(source, dict) and source.get("source_type") == "primary" for source in sources
    ):
        errors.append(f"{prefix}: verified-primary requires a primary source")
    if status == "corroborated":
        identities = {
            (source.get("publisher"), source.get("url") or source.get("local_path"))
            for source in sources
            if isinstance(source, dict)
        }
        publishers = {publisher for publisher, _ in identities if publisher}
        if len(identities) < 2 or len(publishers) < 2:
            errors.append(f"{prefix}: corroborated requires at least two independent sources")
    if status in {"disputed", "unverified"} and item.get("decision_eligible") is not False:
        errors.append(f"{prefix}: {status} requires decision_eligible=false")
    if (
        status == "single-source"
        and item.get("critical") is True
        and item.get("decision_eligible") is not False
    ):
        errors.append(f"{prefix}: critical single-source evidence requires decision_eligible=false")
    return errors


def _validate_record(item, prefix, seen):
    errors = []
    missing = _missing_or_blank(item, RECORD_FIELDS - {"notes"})
    if missing:
        errors.append(f"{prefix}: missing fields: {', '.join(missing)}")
    evidence_id = item.get("evidence_id")
    if evidence_id in seen:
        errors.append(f"{prefix}: duplicate evidence_id {evidence_id}")
    elif evidence_id:
        seen.add(evidence_id)
    if item.get("status") not in STATUSES:
        errors.append(f"{prefix}: unknown status {item.get('status')!r}")
    if item.get("evidence_kind") not in EVIDENCE_KINDS:
        errors.append(f"{prefix}: evidence_kind must be fact or data")
    if not isinstance(item.get("decision_eligible"), bool):
        errors.append(f"{prefix}: decision_eligible must be boolean")
    if not isinstance(item.get("critical"), bool):
        errors.append(f"{prefix}: critical must be boolean")
    sources, source_errors = _validate_sources(item, prefix)
    errors.extend(source_errors)
    errors.extend(_validate_data_context(item, prefix))
    errors.extend(_validate_status_semantics(item, sources, prefix))
    return errors


def validate_records(records):
    errors = []
    seen = set()
    for index, item in enumerate(records, start=1):
        prefix = f"record {index}"
        if not isinstance(item, dict):
            errors.append(f"{prefix}: must be a JSON object")
            continue
        errors.extend(_validate_record(item, prefix, seen))
    return errors


def validate_append_only(previous, current):
    if len(current) < len(previous):
        return ["current ledger deleted historical records"]
    for index, old_item in enumerate(previous):
        if current[index] != old_item:
            return [f"historical record {index + 1} was rewritten"]
    return []


def validate_file_append_only(previous_path, current_path):
    try:
        previous = Path(previous_path).read_bytes()
        current = Path(current_path).read_bytes()
    except OSError as exc:
        return [f"cannot compare ledger files: {exc}"]
    if not current.startswith(previous):
        return ["historical JSONL byte prefix was deleted or rewritten"]
    return []


def load_jsonl(path):
    records = []
    errors = []
    try:
        lines = Path(path).read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        return [], [f"cannot read {path}: {exc}"]
    for line_number, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError as exc:
            errors.append(f"line {line_number}: invalid JSON: {exc.msg}")
    return records, errors


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ledger", type=Path)
    parser.add_argument(
        "--previous", type=Path, help="Earlier ledger snapshot for append-only validation"
    )
    args = parser.parse_args(argv)
    current, errors = load_jsonl(args.ledger)
    errors.extend(validate_records(current))
    if args.previous:
        previous, previous_errors = load_jsonl(args.previous)
        errors.extend(f"previous: {error}" for error in previous_errors)
        errors.extend(validate_records(previous))
        errors.extend(validate_append_only(previous, current))
        errors.extend(validate_file_append_only(args.previous, args.ledger))
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(f"OK: {len(current)} evidence records validated")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
