"""Event system: dispatcher, event objects and the per-bot registry."""

from leafish.events.dispatcher import EventDispatcher
from leafish.events.event import Event

__all__ = ["Event", "EventDispatcher"]
