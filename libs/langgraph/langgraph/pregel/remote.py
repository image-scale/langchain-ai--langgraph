"""Remote graph execution."""

from __future__ import annotations

from typing import Any, Dict, Optional


class RemoteGraph:
    """Remote graph that delegates execution to a remote service."""

    def __init__(
        self,
        url: str,
        *,
        api_key: Optional[str] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> None:
        self.url = url
        self.api_key = api_key
        self.headers = headers or {}

    def invoke(self, input_data: Any, config: Optional[Dict] = None) -> Any:
        """Invoke the remote graph."""
        raise NotImplementedError("RemoteGraph.invoke not implemented")

    async def ainvoke(self, input_data: Any, config: Optional[Dict] = None) -> Any:
        """Invoke the remote graph asynchronously."""
        raise NotImplementedError("RemoteGraph.ainvoke not implemented")


__all__ = ["RemoteGraph"]
