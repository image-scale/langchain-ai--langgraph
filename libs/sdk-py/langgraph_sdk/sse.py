"""Server-sent events decoder."""

from __future__ import annotations

from typing import Iterator, Union

BytesLike = Union[bytes, bytearray, memoryview]


class BytesLineDecoder:
    """Decode bytes into lines."""

    def __init__(self) -> None:
        self._buffer = b""

    def decode(self, data: BytesLike) -> Iterator[str]:
        """Decode bytes data into lines."""
        if isinstance(data, memoryview):
            data = bytes(data)
        elif isinstance(data, bytearray):
            data = bytes(data)

        self._buffer += data
        lines = self._buffer.split(b"\n")
        self._buffer = lines[-1]

        for line in lines[:-1]:
            yield line.decode("utf-8")

    def flush(self) -> Iterator[str]:
        """Flush any remaining data."""
        if self._buffer:
            yield self._buffer.decode("utf-8")
            self._buffer = b""


class SSEDecoder:
    """Decode server-sent events."""

    def __init__(self) -> None:
        self._line_decoder = BytesLineDecoder()
        self._event = ""
        self._data: list[str] = []

    def decode(self, data: BytesLike) -> Iterator[tuple[str, str]]:
        """Decode bytes data into SSE events."""
        for line in self._line_decoder.decode(data):
            if line.startswith("event:"):
                self._event = line[6:].strip()
            elif line.startswith("data:"):
                self._data.append(line[5:].strip())
            elif line == "" and self._data:
                # Empty line signals end of event
                event = self._event or "message"
                data_str = "\n".join(self._data)
                self._event = ""
                self._data = []
                yield (event, data_str)

    def flush(self) -> Iterator[tuple[str, str]]:
        """Flush any remaining data."""
        for line in self._line_decoder.flush():
            if line.startswith("event:"):
                self._event = line[6:].strip()
            elif line.startswith("data:"):
                self._data.append(line[5:].strip())

        if self._data:
            event = self._event or "message"
            data_str = "\n".join(self._data)
            self._event = ""
            self._data = []
            yield (event, data_str)
