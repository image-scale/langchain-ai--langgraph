"""SQLite checkpoint utilities."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple


def _metadata_predicate(
    filter: Optional[Dict[str, Any]],
) -> Tuple[str, List[Any]]:
    """Generate a SQL predicate for metadata filtering."""
    if not filter:
        return "", []

    conditions = []
    params = []

    for key, value in filter.items():
        conditions.append(f"json_extract(metadata, '$.{key}') = ?")
        params.append(value)

    if conditions:
        return " AND " + " AND ".join(conditions), params

    return "", []


def search_where(
    filter: Optional[Dict[str, Any]],
    *,
    prefix: str = "",
) -> Tuple[str, List[Any]]:
    """Generate SQL WHERE clause for searching."""
    predicate, params = _metadata_predicate(filter)

    if prefix:
        where = f"WHERE {prefix}"
        if predicate:
            where += predicate
    elif predicate:
        where = "WHERE 1=1" + predicate
    else:
        where = ""

    return where, params
