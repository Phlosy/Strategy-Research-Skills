#!/usr/bin/env python3
"""data.fetch_raw — download/copy raw data into project data dir (never fake data)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from interface import MissingAdapterError, load_adapter


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--provider", required=True)
    parser.add_argument("--market", required=True)
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--config", default=None)
    args = parser.parse_args(argv)
    try:
        adapter = load_adapter(args.provider, args.market, Path(args.config) if args.config else None)
        adapter.fetch_raw(args.dataset, Path(args.out))
        print(f"OK: {args.dataset} -> {args.out}")
        return 0
    except MissingAdapterError as error:
        print(f"STUB: fetch_raw not executed — {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
