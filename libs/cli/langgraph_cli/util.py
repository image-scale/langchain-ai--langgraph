"""CLI utility functions."""

from __future__ import annotations

from typing import Any, Dict, List


def clean_empty_lines(text: str) -> str:
    """Remove empty lines and trailing whitespace from text."""
    lines = text.split("\n")
    result = []
    for line in lines:
        stripped = line.rstrip()
        if stripped or result:  # Keep line if non-empty or we've started
            result.append(stripped)

    # Remove trailing empty lines
    while result and not result[-1]:
        result.pop()

    return "\n".join(result)


def warn_non_wolfi_distro(image_distro: str) -> None:
    """Warn if using a non-Wolfi distro."""
    if image_distro != "wolfi":
        import warnings
        warnings.warn(
            f"Using {image_distro} distro. Consider using 'wolfi' for better security.",
            stacklevel=2,
        )


def _extract_deployment_url(deployment: Dict[str, Any]) -> str:
    """Extract deployment URL from deployment dict."""
    # Check for custom_url in source_config
    source_config = deployment.get("source_config")
    if source_config and isinstance(source_config, dict):
        custom_url = source_config.get("custom_url")
        if custom_url:
            return custom_url
    # Fall back to url field
    url = deployment.get("url")
    if url:
        return url
    return "-"


def format_deployments_table(deployments: List[Dict[str, Any]]) -> str:
    """Format deployments as a table."""
    if not deployments:
        return "No deployments found."

    headers = ["Deployment ID", "Deployment Name", "Deployment URL"]
    rows = []

    for d in deployments:
        rows.append([
            d.get("id", ""),
            d.get("name", ""),
            _extract_deployment_url(d),
        ])

    # Calculate column widths
    widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], len(str(cell)))

    # Format table
    lines = []
    header_line = " | ".join(h.ljust(widths[i]) for i, h in enumerate(headers))
    lines.append(header_line)
    lines.append("-" * len(header_line))

    for row in rows:
        lines.append(" | ".join(str(cell).ljust(widths[i]) for i, cell in enumerate(row)))

    return "\n".join(lines)


def format_revisions_table(revisions: List[Dict[str, Any]]) -> str:
    """Format revisions as a table."""
    if not revisions:
        return "No revisions found."

    headers = ["Revision ID", "Status", "Created At"]
    rows = []

    for r in revisions:
        rows.append([
            r.get("id", ""),
            r.get("status", ""),
            r.get("created_at", ""),
        ])

    # Calculate column widths
    widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], len(str(cell)))

    # Format table
    lines = []
    header_line = " | ".join(h.ljust(widths[i]) for i, h in enumerate(headers))
    lines.append(header_line)
    lines.append("-" * len(header_line))

    for row in rows:
        lines.append(" | ".join(str(cell).ljust(widths[i]) for i, cell in enumerate(row)))

    return "\n".join(lines)
