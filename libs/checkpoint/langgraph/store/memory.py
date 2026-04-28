"""In-memory store implementation."""

from __future__ import annotations

import asyncio
import math
import re
import threading
from collections.abc import Callable, Iterable
from datetime import datetime, timezone
from fnmatch import fnmatch
from typing import Any, Optional, Protocol, Tuple, Union

from langgraph.store.base import (
    BaseStore,
    GetOp,
    InvalidNamespaceError,
    Item,
    ListNamespacesOp,
    Op,
    PutOp,
    Result,
    SearchOp,
    _validate_namespace,
    get_text_at_path,
)


class EmbeddingProtocol(Protocol):
    """Protocol for embedding functions."""

    dims: int

    def embed(self, texts: list[str]) -> list[list[float]]:
        """Embed a list of texts."""
        ...

    async def aembed(self, texts: list[str]) -> list[list[float]]:
        """Embed a list of texts asynchronously."""
        ...


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    """Compute cosine similarity between two vectors."""
    dot_product = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(x * x for x in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot_product / (norm_a * norm_b)


class InMemoryStore(BaseStore):
    """In-memory store implementation."""

    def __init__(
        self,
        *,
        index: Optional[dict[str, Any]] = None,
    ) -> None:
        self._data: dict[Tuple[str, ...], dict[str, Item]] = {}
        self._embeddings: dict[Tuple[str, str], list[list[float]]] = {}
        self._lock = threading.Lock()

        self._index_config = index
        self._embed_fn: Optional[EmbeddingProtocol] = None
        self._embed_fields: Optional[list[str]] = None

        if index:
            self._embed_fn = index.get("embed")
            self._embed_fields = index.get("fields")

    @property
    def index_config(self) -> Optional[dict[str, Any]]:
        """Get the index configuration."""
        return self._index_config

    def _get_embed_fields(self, value: dict[str, Any], override_fields: Optional[list[str]] = None) -> list[str]:
        """Get the fields to embed from a value."""
        fields = override_fields or self._embed_fields

        if fields:
            return fields

        # Default fields to check
        default_fields = ["text", "content", "description", "body"]
        return [f for f in default_fields if f in value]

    def _embed_value(self, value: dict[str, Any], fields: list[str]) -> list[list[float]]:
        """Embed a value using the specified fields."""
        if not self._embed_fn:
            return []

        texts = []
        for field in fields:
            if field in value and value[field]:
                text = str(value[field])
                if text:
                    texts.append(text)

        if not texts:
            return []

        return self._embed_fn.embed(texts)

    def batch(self, ops: Iterable[Op]) -> list[Result]:
        """Execute a batch of operations."""
        results: list[Result] = []

        with self._lock:
            for op in ops:
                if isinstance(op, GetOp):
                    results.append(self._handle_get(op))
                elif isinstance(op, PutOp):
                    results.append(self._handle_put(op))
                elif isinstance(op, SearchOp):
                    results.append(self._handle_search(op))
                elif isinstance(op, ListNamespacesOp):
                    results.append(self._handle_list_namespaces(op))
                else:
                    results.append(None)

        return results

    def _handle_get(self, op: GetOp) -> Optional[Item]:
        """Handle a get operation."""
        ns_data = self._data.get(op.namespace)
        if ns_data:
            return ns_data.get(op.key)
        return None

    def _handle_put(self, op: PutOp) -> None:
        """Handle a put operation."""
        _validate_namespace(op.namespace, allow_reserved=True)

        if op.value is None:
            # Delete
            if op.namespace in self._data:
                self._data[op.namespace].pop(op.key, None)
            # Clean up embeddings
            embed_key = (":".join(op.namespace), op.key)
            self._embeddings.pop(embed_key, None)
        else:
            # Insert/update
            now = datetime.now(timezone.utc)

            existing = None
            if op.namespace in self._data:
                existing = self._data[op.namespace].get(op.key)

            item = Item(
                value=op.value,
                key=op.key,
                namespace=op.namespace,
                created_at=existing.created_at if existing else now,
                updated_at=now,
            )

            if op.namespace not in self._data:
                self._data[op.namespace] = {}
            self._data[op.namespace][op.key] = item

            # Handle embedding
            embed_key = (":".join(op.namespace), op.key)
            if op.index is False:
                # Don't index - remove any existing embeddings
                self._embeddings.pop(embed_key, None)
            elif self._embed_fn:
                # Determine fields to embed
                if isinstance(op.index, list):
                    fields = op.index
                else:
                    fields = self._get_embed_fields(op.value)

                embeddings = self._embed_value(op.value, fields)
                if embeddings:
                    self._embeddings[embed_key] = embeddings

        return None

    def _handle_search(self, op: SearchOp) -> list[Item]:
        """Handle a search operation."""
        results: list[Item] = []

        for namespace, ns_data in self._data.items():
            # Check namespace prefix match
            if len(namespace) < len(op.namespace_prefix):
                continue
            if namespace[: len(op.namespace_prefix)] != op.namespace_prefix:
                continue

            for item in ns_data.values():
                # Apply filter
                if op.filter and not self._matches_filter(item.value, op.filter):
                    continue

                # Clone item for potential score modification
                result_item = Item(
                    value=item.value,
                    key=item.key,
                    namespace=item.namespace,
                    created_at=item.created_at,
                    updated_at=item.updated_at,
                    score=None,
                )

                # Calculate score if query provided
                if op.query and self._embed_fn:
                    embed_key = (":".join(namespace), item.key)
                    item_embeddings = self._embeddings.get(embed_key)

                    if item_embeddings:
                        query_embedding = self._embed_fn.embed([op.query])[0]
                        max_score = 0.0
                        for emb in item_embeddings:
                            score = _cosine_similarity(query_embedding, emb)
                            max_score = max(max_score, score)
                        result_item.score = max_score

                results.append(result_item)

        # Sort by score if query provided
        if op.query:
            results.sort(key=lambda x: (x.score is None, -(x.score or 0)))
        else:
            # Sort by updated_at descending
            results.sort(key=lambda x: x.updated_at, reverse=True)

        # Apply pagination
        return results[op.offset : op.offset + op.limit]

    def _matches_filter(self, value: dict[str, Any], filter: dict[str, Any]) -> bool:
        """Check if a value matches a filter."""
        for key, condition in filter.items():
            item_value = value.get(key)

            if isinstance(condition, dict):
                # Comparison operators
                for op_name, op_value in condition.items():
                    if op_name == "$gt":
                        if item_value is None or item_value <= op_value:
                            return False
                    elif op_name == "$gte":
                        if item_value is None or item_value < op_value:
                            return False
                    elif op_name == "$lt":
                        if item_value is None or item_value >= op_value:
                            return False
                    elif op_name == "$lte":
                        if item_value is None or item_value > op_value:
                            return False
                    elif op_name == "$ne":
                        if item_value == op_value:
                            return False
                    elif op_name == "$in":
                        if item_value not in op_value:
                            return False
                    elif op_name == "$nin":
                        if item_value in op_value:
                            return False
            else:
                # Exact match
                if item_value != condition:
                    return False

        return True

    def _handle_list_namespaces(self, op: ListNamespacesOp) -> list[Tuple[str, ...]]:
        """Handle a list namespaces operation."""
        namespaces: set[Tuple[str, ...]] = set()

        for namespace in self._data.keys():
            # Apply prefix filter
            if op.prefix:
                if len(namespace) < len(op.prefix):
                    continue
                match = True
                for i, part in enumerate(op.prefix):
                    if part == "*":
                        continue
                    if i >= len(namespace) or namespace[i] != part:
                        match = False
                        break
                if not match:
                    continue

            # Apply suffix filter
            if op.suffix:
                if len(namespace) < len(op.suffix):
                    continue
                match = True
                for i, part in enumerate(reversed(op.suffix)):
                    idx = len(namespace) - 1 - i
                    if part == "*":
                        continue
                    if idx < 0 or namespace[idx] != part:
                        match = False
                        break
                if not match:
                    continue

            # Apply max_depth
            if op.max_depth is not None:
                namespaces.add(namespace[: op.max_depth])
            else:
                namespaces.add(namespace)

        # Sort and paginate
        sorted_namespaces = sorted(namespaces)
        return sorted_namespaces[op.offset : op.offset + op.limit]
