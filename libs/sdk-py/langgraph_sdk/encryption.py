"""SDK encryption utilities."""

from __future__ import annotations

from typing import Any, Callable, Dict, Optional


class DuplicateHandlerError(Exception):
    """Error raised when a duplicate encryption handler is registered."""

    pass


class Encryption:
    """Encryption handler registry."""

    _handlers: Dict[str, Callable[[bytes], bytes]] = {}

    @classmethod
    def register(cls, name: str, handler: Callable[[bytes], bytes]) -> None:
        """Register an encryption handler."""
        if name in cls._handlers:
            raise DuplicateHandlerError(f"Handler '{name}' already registered")
        cls._handlers[name] = handler

    @classmethod
    def encrypt(cls, name: str, data: bytes) -> bytes:
        """Encrypt data using the named handler."""
        handler = cls._handlers.get(name)
        if not handler:
            raise ValueError(f"Unknown encryption handler: {name}")
        return handler(data)

    @classmethod
    def unregister(cls, name: str) -> None:
        """Unregister an encryption handler."""
        cls._handlers.pop(name, None)
