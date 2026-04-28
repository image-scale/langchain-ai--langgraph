"""LangGraph SDK client implementations."""

from __future__ import annotations

import json
from typing import Any, Dict, Optional, Union

import httpx


def _aencode_json(obj: Any) -> bytes:
    """Encode object to JSON bytes (async)."""
    return json.dumps(obj).encode("utf-8")


def _adecode_json(data: Union[bytes, str]) -> Any:
    """Decode JSON bytes to object (async)."""
    if isinstance(data, bytes):
        data = data.decode("utf-8")
    return json.loads(data)


def _encode_json(obj: Any) -> bytes:
    """Encode object to JSON bytes."""
    return json.dumps(obj).encode("utf-8")


def _decode_json(data: Union[bytes, str]) -> Any:
    """Decode JSON bytes to object."""
    if isinstance(data, bytes):
        data = data.decode("utf-8")
    return json.loads(data)


def configure_loopback_transports(
    async_transport: Optional[httpx.AsyncBaseTransport] = None,
    sync_transport: Optional[httpx.BaseTransport] = None,
) -> None:
    """Configure loopback transports for testing."""
    global _loopback_async_transport, _loopback_sync_transport
    _loopback_async_transport = async_transport
    _loopback_sync_transport = sync_transport


_loopback_async_transport: Optional[httpx.AsyncBaseTransport] = None
_loopback_sync_transport: Optional[httpx.BaseTransport] = None


class HttpClient:
    """Async HTTP client wrapper."""

    def __init__(self, client: httpx.AsyncClient) -> None:
        self.client = client

    async def get(self, path: str, **kwargs) -> httpx.Response:
        return await self.client.get(path, **kwargs)

    async def post(self, path: str, **kwargs) -> httpx.Response:
        return await self.client.post(path, **kwargs)

    async def put(self, path: str, **kwargs) -> httpx.Response:
        return await self.client.put(path, **kwargs)

    async def patch(self, path: str, **kwargs) -> httpx.Response:
        return await self.client.patch(path, **kwargs)

    async def delete(self, path: str, **kwargs) -> httpx.Response:
        return await self.client.delete(path, **kwargs)


class SyncHttpClient:
    """Sync HTTP client wrapper."""

    def __init__(self, client: httpx.Client) -> None:
        self.client = client

    def get(self, path: str, **kwargs) -> httpx.Response:
        return self.client.get(path, **kwargs)

    def post(self, path: str, **kwargs) -> httpx.Response:
        return self.client.post(path, **kwargs)

    def put(self, path: str, **kwargs) -> httpx.Response:
        return self.client.put(path, **kwargs)

    def patch(self, path: str, **kwargs) -> httpx.Response:
        return self.client.patch(path, **kwargs)

    def delete(self, path: str, **kwargs) -> httpx.Response:
        return self.client.delete(path, **kwargs)


class AssistantsClient:
    """Async assistants client."""

    def __init__(self, http: HttpClient) -> None:
        self.http = http

    async def list(self, **kwargs):
        return await self.http.get("/assistants", **kwargs)

    async def get(self, assistant_id: str, **kwargs):
        return await self.http.get(f"/assistants/{assistant_id}", **kwargs)

    async def create(self, **kwargs):
        return await self.http.post("/assistants", **kwargs)

    async def update(self, assistant_id: str, **kwargs):
        return await self.http.patch(f"/assistants/{assistant_id}", **kwargs)

    async def delete(self, assistant_id: str, **kwargs):
        return await self.http.delete(f"/assistants/{assistant_id}", **kwargs)


class SyncAssistantsClient:
    """Sync assistants client."""

    def __init__(self, http: SyncHttpClient) -> None:
        self.http = http

    def list(self, **kwargs):
        return self.http.get("/assistants", **kwargs)

    def get(self, assistant_id: str, **kwargs):
        return self.http.get(f"/assistants/{assistant_id}", **kwargs)

    def create(self, **kwargs):
        return self.http.post("/assistants", **kwargs)

    def update(self, assistant_id: str, **kwargs):
        return self.http.patch(f"/assistants/{assistant_id}", **kwargs)

    def delete(self, assistant_id: str, **kwargs):
        return self.http.delete(f"/assistants/{assistant_id}", **kwargs)


class ThreadsClient:
    """Async threads client."""

    def __init__(self, http: HttpClient) -> None:
        self.http = http

    async def list(self, **kwargs):
        return await self.http.get("/threads", **kwargs)

    async def get(self, thread_id: str, **kwargs):
        return await self.http.get(f"/threads/{thread_id}", **kwargs)

    async def create(self, **kwargs):
        return await self.http.post("/threads", **kwargs)

    async def update(self, thread_id: str, **kwargs):
        return await self.http.patch(f"/threads/{thread_id}", **kwargs)

    async def delete(self, thread_id: str, **kwargs):
        return await self.http.delete(f"/threads/{thread_id}", **kwargs)


class SyncThreadsClient:
    """Sync threads client."""

    def __init__(self, http: SyncHttpClient) -> None:
        self.http = http

    def list(self, **kwargs):
        return self.http.get("/threads", **kwargs)

    def get(self, thread_id: str, **kwargs):
        return self.http.get(f"/threads/{thread_id}", **kwargs)

    def create(self, **kwargs):
        return self.http.post("/threads", **kwargs)

    def update(self, thread_id: str, **kwargs):
        return self.http.patch(f"/threads/{thread_id}", **kwargs)

    def delete(self, thread_id: str, **kwargs):
        return self.http.delete(f"/threads/{thread_id}", **kwargs)


class RunsClient:
    """Async runs client."""

    def __init__(self, http: HttpClient) -> None:
        self.http = http

    async def list(self, thread_id: str, **kwargs):
        return await self.http.get(f"/threads/{thread_id}/runs", **kwargs)

    async def get(self, thread_id: str, run_id: str, **kwargs):
        return await self.http.get(f"/threads/{thread_id}/runs/{run_id}", **kwargs)

    async def create(self, thread_id: str, **kwargs):
        return await self.http.post(f"/threads/{thread_id}/runs", **kwargs)

    async def stream(self, thread_id: str, **kwargs):
        return await self.http.post(f"/threads/{thread_id}/runs/stream", **kwargs)


class SyncRunsClient:
    """Sync runs client."""

    def __init__(self, http: SyncHttpClient) -> None:
        self.http = http

    def list(self, thread_id: str, **kwargs):
        return self.http.get(f"/threads/{thread_id}/runs", **kwargs)

    def get(self, thread_id: str, run_id: str, **kwargs):
        return self.http.get(f"/threads/{thread_id}/runs/{run_id}", **kwargs)

    def create(self, thread_id: str, **kwargs):
        return self.http.post(f"/threads/{thread_id}/runs", **kwargs)

    def stream(self, thread_id: str, **kwargs):
        return self.http.post(f"/threads/{thread_id}/runs/stream", **kwargs)


class CronClient:
    """Async cron client."""

    def __init__(self, http: HttpClient) -> None:
        self.http = http

    async def list(self, **kwargs):
        return await self.http.get("/crons", **kwargs)

    async def get(self, cron_id: str, **kwargs):
        return await self.http.get(f"/crons/{cron_id}", **kwargs)

    async def create(self, **kwargs):
        return await self.http.post("/crons", **kwargs)

    async def delete(self, cron_id: str, **kwargs):
        return await self.http.delete(f"/crons/{cron_id}", **kwargs)


class SyncCronClient:
    """Sync cron client."""

    def __init__(self, http: SyncHttpClient) -> None:
        self.http = http

    def list(self, **kwargs):
        return self.http.get("/crons", **kwargs)

    def get(self, cron_id: str, **kwargs):
        return self.http.get(f"/crons/{cron_id}", **kwargs)

    def create(self, **kwargs):
        return self.http.post("/crons", **kwargs)

    def delete(self, cron_id: str, **kwargs):
        return self.http.delete(f"/crons/{cron_id}", **kwargs)


class StoreClient:
    """Async store client."""

    def __init__(self, http: HttpClient) -> None:
        self.http = http

    async def get(self, namespace: str, key: str, **kwargs):
        return await self.http.get(f"/store/{namespace}/{key}", **kwargs)

    async def put(self, namespace: str, key: str, value: Any, **kwargs):
        return await self.http.put(f"/store/{namespace}/{key}", json=value, **kwargs)

    async def delete(self, namespace: str, key: str, **kwargs):
        return await self.http.delete(f"/store/{namespace}/{key}", **kwargs)

    async def search(self, namespace: str, **kwargs):
        return await self.http.post(f"/store/{namespace}/search", **kwargs)


class SyncStoreClient:
    """Sync store client."""

    def __init__(self, http: SyncHttpClient) -> None:
        self.http = http

    def get(self, namespace: str, key: str, **kwargs):
        return self.http.get(f"/store/{namespace}/{key}", **kwargs)

    def put(self, namespace: str, key: str, value: Any, **kwargs):
        return self.http.put(f"/store/{namespace}/{key}", json=value, **kwargs)

    def delete(self, namespace: str, key: str, **kwargs):
        return self.http.delete(f"/store/{namespace}/{key}", **kwargs)

    def search(self, namespace: str, **kwargs):
        return self.http.post(f"/store/{namespace}/search", **kwargs)


class LangGraphClient:
    """Async LangGraph client."""

    def __init__(
        self,
        url: str = "http://localhost:8123",
        *,
        api_key: Optional[str] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> None:
        headers = headers or {}
        if api_key:
            headers["x-api-key"] = api_key

        transport = _loopback_async_transport
        self._client = httpx.AsyncClient(
            base_url=url,
            headers=headers,
            transport=transport,
        )
        self.http = HttpClient(self._client)
        self.assistants = AssistantsClient(self.http)
        self.threads = ThreadsClient(self.http)
        self.runs = RunsClient(self.http)
        self.crons = CronClient(self.http)
        self.store = StoreClient(self.http)

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self._client.aclose()


class SyncLangGraphClient:
    """Sync LangGraph client."""

    def __init__(
        self,
        url: str = "http://localhost:8123",
        *,
        api_key: Optional[str] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> None:
        headers = headers or {}
        if api_key:
            headers["x-api-key"] = api_key

        transport = _loopback_sync_transport
        self._client = httpx.Client(
            base_url=url,
            headers=headers,
            transport=transport,
        )
        self.http = SyncHttpClient(self._client)
        self.assistants = SyncAssistantsClient(self.http)
        self.threads = SyncThreadsClient(self.http)
        self.runs = SyncRunsClient(self.http)
        self.crons = SyncCronClient(self.http)
        self.store = SyncStoreClient(self.http)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self._client.close()


def get_client(
    url: str = "http://localhost:8123",
    *,
    api_key: Optional[str] = None,
    headers: Optional[Dict[str, str]] = None,
) -> LangGraphClient:
    """Get an async LangGraph client."""
    return LangGraphClient(url, api_key=api_key, headers=headers)


def get_sync_client(
    url: str = "http://localhost:8123",
    *,
    api_key: Optional[str] = None,
    headers: Optional[Dict[str, str]] = None,
) -> SyncLangGraphClient:
    """Get a sync LangGraph client."""
    return SyncLangGraphClient(url, api_key=api_key, headers=headers)


__all__ = [
    "AssistantsClient",
    "CronClient",
    "HttpClient",
    "LangGraphClient",
    "RunsClient",
    "StoreClient",
    "SyncAssistantsClient",
    "SyncCronClient",
    "SyncHttpClient",
    "SyncLangGraphClient",
    "SyncRunsClient",
    "SyncStoreClient",
    "SyncThreadsClient",
    "ThreadsClient",
    "_adecode_json",
    "_aencode_json",
    "_decode_json",
    "_encode_json",
    "configure_loopback_transports",
    "get_client",
    "get_sync_client",
]
