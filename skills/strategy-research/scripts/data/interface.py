#!/usr/bin/env python3
"""Provider adapter interface for market data scripts.

No API keys are stored in the Skill. Adapters are loaded from the user
project configuration; without an adapter, scripts must fail clearly and
must never fabricate data.
"""

from __future__ import annotations

import abc
import importlib.util
import sys
from pathlib import Path


class MissingAdapterError(RuntimeError):
    pass


class ProviderAdapter(abc.ABC):
    market: str = "common"

    @abc.abstractmethod
    def discover(self, query: dict) -> list[dict]:
        """Return available datasets matching query."""

    @abc.abstractmethod
    def fetch_metadata(self, dataset: str) -> dict:
        """Return dataset metadata without downloading raw data."""

    @abc.abstractmethod
    def fetch_raw(self, dataset: str, target: Path) -> None:
        """Download raw data into target; caller owns hashing."""


def load_adapter(provider: str, market: str, project_config: Path | None = None):
    try:
        import provider_registry
        import providers.fixture_provider
        import providers.local_file_provider

        providers.fixture_provider.register_provider()
        providers.local_file_provider.register_provider()
        cls = provider_registry.resolve(provider)
        if cls is not None:
            return cls(market=market)
    except ImportError:
        pass
    candidates = []
    if project_config is not None:
        candidates.append(project_config / f"adapters/{provider}_{market}.py")
        candidates.append(project_config / f"adapters/{provider}.py")
    candidates.append(Path(__file__).resolve().parent / f"adapters/{provider}_{market}.py")
    candidates.append(Path(__file__).resolve().parent / f"adapters/{provider}.py")
    for candidate in candidates:
        if candidate.is_file():
            spec = importlib.util.spec_from_file_location(f"adapter_{provider}_{market}", candidate)
            module = importlib.util.module_from_spec(spec)
            sys.modules[spec.name] = module
            spec.loader.exec_module(module)
            for attr in dir(module):
                value = getattr(module, attr)
                if isinstance(value, type) and issubclass(value, ProviderAdapter) and value is not ProviderAdapter:
                    return value(market=market)
    raise MissingAdapterError(
        f"no provider adapter configured for provider={provider!r} market={market!r}; "
        "place adapter in <project>/adapters/ or pass --adapter. Nothing fetched or written."
    )


def stub_exit(provider: str, market: str, action: str, project_config: Path | None = None) -> int:
    try:
        load_adapter(provider, market, project_config)
    except MissingAdapterError as error:
        print(f"STUB: {action} not executed — {error}", file=sys.stderr)
        return 2
    return 0
