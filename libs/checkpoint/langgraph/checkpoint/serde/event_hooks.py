"""Event hooks for serialization."""

from __future__ import annotations

from typing import Any, Callable, TypedDict, Union

# Global list of event listeners
_listeners: list[Callable[["SerdeEvent"], None]] = []


class SerdeEvent(TypedDict, total=False):
    """Event emitted during serialization/deserialization."""

    kind: str
    module: str
    name: str


def register_serde_event_listener(
    listener: Callable[[SerdeEvent], None]
) -> Callable[[], None]:
    """Register a listener for serde events.

    Returns a callable to unregister the listener.
    """
    _listeners.append(listener)

    def unregister():
        _listeners.remove(listener)

    return unregister


def emit_serde_event(event: SerdeEvent) -> None:
    """Emit a serde event to all registered listeners."""
    for listener in _listeners:
        listener(event)
