#!/usr/bin/env python3
"""data.discover — list available datasets via a provider adapter (fixture/local/configured)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from interface import MissingAdapterError, load_adapter


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--provider", required=True)
    parser.add_argument("--market", required=True)
    parser.add_argument("--config", default=None)
    args = parser.parse_args(argv)
    try:
        adapter = load_adapter(args.provider, args.market, Path(args.config) if args.config else None)
        for item in adapter.discover({}):
            print(item["dataset"])
        return 0
    except MissingAdapterError as error:
        print(f"STUB: discover not executed — {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
