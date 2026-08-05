#!/usr/bin/env python3
"""data.point_in_time_check — verify timestamp availability via provider adapter."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from interface import MissingAdapterError, load_adapter


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--provider", required=True)
    parser.add_argument("--market", required=True)
    parser.add_argument("--rows", required=True)
    parser.add_argument("--config", default=None)
    args = parser.parse_args(argv)
    rows = json.loads(Path(args.rows).read_text(encoding="utf-8"))
    try:
        adapter = load_adapter(args.provider, args.market, Path(args.config) if args.config else None)
        errors = adapter.point_in_time_check(rows)
        if errors:
            for error in errors:
                print(f"ERROR: {error}", file=sys.stderr)
            return 1
        print("OK: 点时检查通过")
        return 0
    except MissingAdapterError as error:
        print(f"STUB: point_in_time_check not executed — {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
