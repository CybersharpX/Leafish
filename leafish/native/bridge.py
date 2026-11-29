"""Lazy access to the compiled ``leafish._native`` extension.

The native module is only importable when Leafish was built with its
C++ components (source build or wheel with bundled extension). All
higher-level APIs go through :class:`NativeClient`, which raises a
clear error when the extension is unavailable.
"""

from __future__ import annotations

import logging
from typing import Any

log = logging.getLogger("leafish.native")

_native: Any | None = None
_native_error: Exception | None = None


def _load() -> Any:
    global _native, _native_error
    if _native is not None:
        return _native
    if _native_error is not None:
        raise NativeUnavailableError(str(_native_error)) from _native_error
    try:
        from leafish import _native as mod  # type: ignore[attr-defined]

        _native = mod
        return mod
    except Exception as exc:  # ImportError or missing DLL dependency
        _native_error = exc
        raise NativeUnavailableError(
            "The leafish native extension (leafish._native) is not available. "
            "Build Leafish from source with the Botcraft submodule initialized, "
            f"or install a wheel that bundles it. Original error: {exc}"
        ) from exc


class NativeUnavailableError(RuntimeError):
    """Raised when the compiled native bridge cannot be loaded."""


def native_module() -> Any:
    """Return the compiled ``leafish._native`` module."""
    return _load()


def create_native_client() -> Any:
    """Instantiate a native Botcraft client."""
    return _load().NativeClient()
