#!/usr/bin/env python3
"""Provider Registry: built-in fixture/local providers plus future registered adapters."""

from __future__ import annotations


_REGISTRY: dict[str, type] = {}


def register(name: str, cls: type) -> None:
    _REGISTRY[name] = cls


def resolve(name: str):
    return _REGISTRY.get(name)


def available() -> list[str]:
    return sorted(_REGISTRY)
