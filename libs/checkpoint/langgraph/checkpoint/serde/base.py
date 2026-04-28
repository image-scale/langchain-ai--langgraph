"""Base serializer protocol."""

from __future__ import annotations

from typing import Any, Protocol, Tuple, runtime_checkable


@runtime_checkable
class SerializerProtocol(Protocol):
    """Protocol for serializers."""

    def dumps(self, obj: Any) -> bytes:
        """Serialize an object to bytes."""
        ...

    def loads(self, data: bytes) -> Any:
        """Deserialize bytes to an object."""
        ...

    def dumps_typed(self, obj: Any) -> Tuple[str, bytes]:
        """Serialize an object to typed bytes."""
        ...

    def loads_typed(self, data: Tuple[str, bytes]) -> Any:
        """Deserialize typed bytes to an object."""
        ...


@runtime_checkable
class CipherProtocol(Protocol):
    """Protocol for encryption ciphers."""

    def encrypt(self, data: bytes) -> bytes:
        """Encrypt data."""
        ...

    def decrypt(self, data: bytes) -> bytes:
        """Decrypt data."""
        ...
