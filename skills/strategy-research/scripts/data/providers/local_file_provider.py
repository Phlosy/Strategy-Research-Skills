#!/usr/bin/env python3
"""Local file provider: CSV/JSON with field mapping, timestamp/timezone config and hashing."""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from interface import ProviderAdapter


class LocalFileProvider(ProviderAdapter):
    def __init__(self, market: str = "common", data_dir: Path | None = None, mapping: dict | None = None, timestamp_field: str = "timestamp", timezone: str = "UTC"):
        self.market = market
        self.data_dir = data_dir
        self.mapping = mapping or {}
        self.timestamp_field = timestamp_field
        self.timezone = timezone

    def discover(self, query: dict) -> list[dict]:
        if self.data_dir is None or not self.data_dir.is_dir():
            return []
        return [{"dataset": path.stem, "path": str(path)} for path in sorted(self.data_dir.iterdir()) if path.suffix in (".csv", ".json")]

    def fetch_metadata(self, dataset: str) -> dict:
        return {"dataset": dataset, "mapping": self.mapping, "timestamp_field": self.timestamp_field, "timezone": self.timezone, "source": "local-file"}

    def fetch_raw(self, dataset: str, target: Path) -> None:
        if self.data_dir is None:
            raise FileNotFoundError("未配置 data_dir")
        source = self.data_dir / f"{dataset}.csv" if (self.data_dir / f"{dataset}.csv").exists() else self.data_dir / f"{dataset}.json"
        if not source.is_file():
            raise FileNotFoundError(f"本地数据不存在: {source}")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(source.read_bytes())

    def normalize(self, raw_path: Path, out_dir: Path, mapping: dict | None = None) -> Path:
        mapping = mapping or self.mapping
        rows = self._read_rows(raw_path)
        normalized_rows = [
            {target: row.get(source) for source, target in mapping.items()} | row
            for row in rows
        ]
        out_dir.mkdir(parents=True, exist_ok=True)
        normalized = out_dir / f"{raw_path.stem}.normalized.json"
        normalized.write_text(json.dumps(normalized_rows, ensure_ascii=False, indent=1), encoding="utf-8")
        return normalized

    def snapshot(self, target: Path, manifest_path: Path | None = None) -> dict:
        manifest_path = manifest_path or target / "snapshot-manifest.json"
        manifest = {"files": {}, "timezone": self.timezone}
        for path in sorted(target.rglob("*")):
            if path.is_file():
                manifest["files"][str(path.relative_to(target))] = hashlib.sha256(path.read_bytes()).hexdigest()
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
        return manifest

    def validate(self, rows: list[dict]) -> list[str]:
        required = {"open", "high", "low", "close", "volume"}
        return [f"row {i}: missing {required - set(row)}" for i, row in enumerate(rows) if not required.issubset(row)]

    def point_in_time_check(self, rows: list[dict]) -> list[str]:
        if rows and self.timestamp_field not in rows[0]:
            return [f"缺少 {self.timestamp_field} 字段"]
        return []

    def _read_rows(self, path: Path) -> list[dict]:
        if path.suffix == ".json":
            return json.loads(path.read_text(encoding="utf-8"))
        with path.open(newline="", encoding="utf-8") as handle:
            return list(csv.DictReader(handle))


def register_provider() -> None:
    import provider_registry

    provider_registry.register("local", LocalFileProvider)
