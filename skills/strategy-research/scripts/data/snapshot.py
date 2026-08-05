#!/usr/bin/env python3
"""data.snapshot — freeze a point-in-time snapshot with hashes (stub unless adapter configured)."""

from __future__ import annotations

import argparse
from pathlib import Path

from interface import stub_exit


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--provider", required=True)
    parser.add_argument("--market", required=True)
    parser.add_argument("--config", default=None)
    args = parser.parse_args(argv)
    return stub_exit(args.provider, args.market, "snapshot", Path(args.config) if args.config else None)


if __name__ == "__main__":
    raise SystemExit(main())
