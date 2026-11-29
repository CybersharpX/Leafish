"""Event object passed to handlers (advanced API).

The simple callback API (`@bot.on("chat")`) receives positional args;
handlers may also accept a single :class:`Event` argument to access
metadata such as the emitting bot and timestamp.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from leafish.core.bot import Leafish


@dataclass(slots=True)
class Event:
    """A dispatched Leafish event."""

    name: str
    args: tuple[Any, ...] = ()
    bot: Leafish | None = field(default=None, repr=False)
    timestamp: float = field(default_factory=time.monotonic)

    def __iter__(self):  # allow `name, *args = event`
        yield self.name
        yield from self.args
