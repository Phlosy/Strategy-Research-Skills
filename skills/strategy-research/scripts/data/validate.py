#!/usr/bin/env python3
"""data.validate — validate normalized rows against Market Pack contract."""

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
        errors = adapter.validate(rows)
        if errors:
            for error in errors:
                print(f"ERROR: {error}", file=sys.stderr)
            return 1
        print("OK: 数据通过契约校验")
        return 0
    except MissingAdapterError as error:
        print(f"STUB: validate not executed — {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
