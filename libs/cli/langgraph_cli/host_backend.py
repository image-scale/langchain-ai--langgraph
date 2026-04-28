"""Host backend client for the CLI."""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

import httpx


class HostBackendError(Exception):
    """Error from the host backend."""

    def __init__(self, message: str, status_code: int = 0) -> None:
        super().__init__(message)
        self.status_code = status_code


class HostBackendClient:
    """Client for interacting with the LangGraph host backend."""

    def __init__(
        self,
        base_url: str,
        api_key: str,
    ) -> None:
        if not base_url:
            raise ValueError("Host backend URL is required")

        base_url = base_url.rstrip("/")
        self._client = httpx.Client(
            base_url=base_url,
            headers={"X-Api-Key": api_key, "Accept": "application/json"},
            timeout=30,
        )

    def _request(
        self,
        method: str,
        path: str,
        *,
        json: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
    ) -> Any:
        """Make a request to the host backend."""
        response = self._client.request(
            method,
            path,
            json=json,
            params=params,
        )

        if response.status_code >= 400:
            try:
                error_data = response.json()
                message = error_data.get("detail", str(error_data))
            except Exception:
                message = response.text or f"HTTP {response.status_code}"

            raise HostBackendError(message, response.status_code)

        if response.status_code == 204:
            return None

        return response.json()

    def list_deployments(self, tenant_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """List deployments."""
        params = {}
        if tenant_id:
            params["tenant_id"] = tenant_id
        return self._request("GET", "/deployments", params=params)

    def get_deployment(self, deployment_id: str) -> Dict[str, Any]:
        """Get a deployment by ID."""
        return self._request("GET", f"/deployments/{deployment_id}")

    def create_deployment(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new deployment."""
        return self._request("POST", "/deployments", json=data)

    def update_deployment(
        self, deployment_id: str, data: Dict[str, Any], *, secrets: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """Update a deployment."""
        payload = dict(data)
        if secrets is not None:
            payload["secrets"] = secrets
        return self._request("PATCH", f"/deployments/{deployment_id}", json=payload)

    def delete_deployment(self, deployment_id: str) -> None:
        """Delete a deployment."""
        self._request("DELETE", f"/deployments/{deployment_id}")

    def list_revisions(self, deployment_id: str) -> List[Dict[str, Any]]:
        """List revisions for a deployment."""
        return self._request("GET", f"/deployments/{deployment_id}/revisions")

    def get_revision(self, deployment_id: str, revision_id: str) -> Dict[str, Any]:
        """Get a specific revision."""
        return self._request("GET", f"/deployments/{deployment_id}/revisions/{revision_id}")

    def get_build_logs(self, deployment_id: str, revision_id: str) -> str:
        """Get build logs for a revision."""
        return self._request("GET", f"/deployments/{deployment_id}/revisions/{revision_id}/logs")

    def request_push_token(self, deployment_id: str) -> Dict[str, Any]:
        """Request a push token for a deployment."""
        return self._request("POST", f"/deployments/{deployment_id}/push-token")
