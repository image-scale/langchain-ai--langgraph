"""Encrypted serializer wrapper."""

from __future__ import annotations

from typing import Any, Tuple

from langgraph.checkpoint.serde.base import CipherProtocol, SerializerProtocol


class EncryptedSerializer:
    """Serializer that encrypts data before storage."""

    def __init__(
        self,
        serde: SerializerProtocol,
        cipher: CipherProtocol,
    ) -> None:
        self.serde = serde
        self.cipher = cipher

    def dumps(self, obj: Any) -> bytes:
        """Serialize and encrypt an object."""
        data = self.serde.dumps(obj)
        return self.cipher.encrypt(data)

    def loads(self, data: bytes) -> Any:
        """Decrypt and deserialize data."""
        decrypted = self.cipher.decrypt(data)
        return self.serde.loads(decrypted)

    def dumps_typed(self, obj: Any) -> Tuple[str, bytes]:
        """Serialize and encrypt an object with type info."""
        type_, data = self.serde.dumps_typed(obj)
        encrypted = self.cipher.encrypt(data)
        return (f"encrypted:{type_}", encrypted)

    def loads_typed(self, data: Tuple[str, bytes]) -> Any:
        """Decrypt and deserialize typed data."""
        type_, encrypted = data
        if type_.startswith("encrypted:"):
            original_type = type_[len("encrypted:"):]
            decrypted = self.cipher.decrypt(encrypted)
            return self.serde.loads_typed((original_type, decrypted))
        return self.serde.loads_typed(data)
