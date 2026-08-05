#!/usr/bin/env python3
"""Offline fixture provider: reads deterministic fixtures from a local directory."""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from interface import ProviderAdapter


class FixtureProvider(ProviderAdapter):
    def __init__(self, market: str = "common", fixture_dir: Path | None = None):
        self.market = market
        self.fixture_dir = fixture_dir or Path(__file__).resolve().parents[3] / "market-packs" / market / "fixtures"

    def discover(self, query: dict) -> list[dict]:
        if not self.fixture_dir.is_dir():
            return []
        return [{"dataset": path.stem, "path": str(path)} for path in sorted(self.fixture_dir.iterdir()) if path.is_file()]

    def fetch_metadata(self, dataset: str) -> dict:
        path = self.fixture_dir / f"{dataset}.csv"
        return {"dataset": dataset, "exists": path.is_file(), "rows": sum(1 for _ in open(path)) if path.is_file() else 0, "source": "fixture"}

    def fetch_raw(self, dataset: str, target: Path) -> None:
        source = self.fixture_dir / f"{dataset}.csv"
        if not source.is_file():
            raise FileNotFoundError(f"fixture 不存在: {source}")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(source.read_bytes())

    def normalize(self, raw_path: Path, out_dir: Path, mapping: dict | None = None) -> Path:
        rows = self._read_rows(raw_path)
        out_dir.mkdir(parents=True, exist_ok=True)
        normalized = out_dir / f"{raw_path.stem}.normalized.json"
        normalized.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
        return normalized

    def snapshot(self, target: Path, manifest_path: Path | None = None) -> dict:
        manifest_path = manifest_path or target / "snapshot-manifest.json"
        manifest = {"files": {}, "created_at": "offline-fixture"}
        for path in sorted(target.rglob("*")):
            if path.is_file():
                manifest["files"][str(path.relative_to(target))] = hashlib.sha256(path.read_bytes()).hexdigest()
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
        return manifest

    def validate(self, rows: list[dict]) -> list[str]:
        required = {"open", "high", "low", "close", "volume"}
        return [f"row {i}: missing {required - set(row)}" for i, row in enumerate(rows) if not required.issubset(row)]

    def point_in_time_check(self, rows: list[dict]) -> list[str]:
        if rows and "timestamp" not in rows[0]:
            return ["缺少 timestamp 字段，无法进行点时检查"]
        return []

    def _read_rows(self, path: Path) -> list[dict]:
        if path.suffix == ".json":
            return json.loads(path.read_text(encoding="utf-8"))
        with path.open(newline="", encoding="utf-8") as handle:
            return list(csv.DictReader(handle))


def register_provider() -> None:
    import provider_registry

    provider_registry.register("fixture", FixtureProvider)
