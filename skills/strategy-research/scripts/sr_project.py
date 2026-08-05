#!/usr/bin/env python3
"""Project-root and registry path helpers for the unified SR skill."""

from __future__ import annotations

from pathlib import Path


REL_ROOT = Path("Docs/strategy-research")


def find_project_root(start=None) -> Path:
    """Walk upward from start (or cwd) until Docs/strategy-research exists or git root found."""
    start = Path(start or Path.cwd()).resolve()
    if start.is_file():
        start = start.parent
    current = start
    while True:
        if (current / REL_ROOT).is_dir():
            return current
        if (current / ".git").exists():
            return current
        if current.parent == current:
            return start
        current = current.parent


def registry_dir(project_root) -> Path:
    return Path(project_root) / REL_ROOT


def registry_path(project_root) -> Path:
    return registry_dir(project_root) / "registry.yaml"


def active_idea_path(project_root) -> Path:
    return registry_dir(project_root) / "active-idea.yaml"


def ideas_dir(project_root) -> Path:
    return registry_dir(project_root) / "ideas"
