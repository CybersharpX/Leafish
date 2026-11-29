"""Factory helpers (create_bot lives on :class:`Leafish`)."""

from __future__ import annotations

from leafish.core.bot import Leafish


def create_bot(*args, **kwargs):
    """Convenience wrapper; prefer ``await Leafish.create_bot(...)``."""
    import asyncio

    return asyncio.ensure_future(Leafish.create_bot(*args, **kwargs))
