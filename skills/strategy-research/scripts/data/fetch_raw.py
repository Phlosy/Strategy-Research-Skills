#!/usr/bin/env python3
"""data.fetch_raw — download raw data (stub unless adapter configured; never fake data)."""

from __future__ import annotations

import argparse
from pathlib import Path

from interface import stub_exit


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--provider", required=True)
    parser.add_argument("--market", required=True)
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--config", default=None)
    args = parser.parse_args(argv)
    return stub_exit(args.provider, args.market, "fetch_raw", Path(args.config) if args.config else None)


if __name__ == "__main__":
    raise SystemExit(main())
