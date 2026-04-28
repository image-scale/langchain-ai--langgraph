"""Docker utilities for the CLI."""

from __future__ import annotations

import subprocess
from typing import Any, NamedTuple, Optional


DEFAULT_POSTGRES_URI = "postgres://postgres:postgres@langgraph-postgres:5432/postgres"


class Version(NamedTuple):
    """A semantic version tuple."""

    major: int
    minor: int
    patch: int = 0


class DockerCapabilities(NamedTuple):
    """Docker capabilities."""

    version_docker: Version
    version_compose: Version
    healthcheck_start_interval: bool = False


def _parse_version(version_str: str) -> Version:
    """Parse a version string into a Version tuple."""
    # Remove any prefix like 'v' or 'Docker version '
    version_str = version_str.strip()
    if version_str.startswith("v"):
        version_str = version_str[1:]
    if version_str.startswith("Docker version "):
        version_str = version_str[len("Docker version "):]

    # Get just the version number part
    parts = version_str.split(".")
    if len(parts) >= 2:
        try:
            major = int(parts[0])
            minor = int(parts[1].split("-")[0].split("+")[0])
            patch = 0
            if len(parts) >= 3:
                patch = int(parts[2].split("-")[0].split("+")[0])
            return Version(major, minor, patch)
        except ValueError:
            pass

    return Version(0, 0, 0)


def compose(
    capabilities: DockerCapabilities,
    *,
    port: int = 8123,
    postgres_uri: Optional[str] = None,
    debugger_port: Optional[int] = None,
    watch: bool = False,
    verbose: bool = False,
) -> str:
    """Generate docker compose configuration."""
    pg_uri = postgres_uri or DEFAULT_POSTGRES_URI

    lines = ["services:"]

    # Redis service
    lines.append("    langgraph-redis:")
    lines.append("        image: redis:6")
    lines.append("        healthcheck:")
    lines.append("            test: redis-cli ping")
    if capabilities.healthcheck_start_interval:
        lines.append("            start_interval: 1s")
    lines.append("            interval: 5s")
    lines.append("            timeout: 1s")
    lines.append("            retries: 5")

    # Postgres service if using default URI
    if postgres_uri is None:
        lines.append("    langgraph-postgres:")
        lines.append("        image: postgres:16")
        lines.append("        ports:")
        lines.append('            - "5433:5432"')
        lines.append("        environment:")
        lines.append("            POSTGRES_DB: postgres")
        lines.append("            POSTGRES_USER: postgres")
        lines.append("            POSTGRES_PASSWORD: postgres")
        lines.append("        volumes:")
        lines.append("            - langgraph-data:/var/lib/postgresql/data")
        lines.append("        healthcheck:")
        lines.append("            test: pg_isready -U postgres")
        if capabilities.healthcheck_start_interval:
            lines.append("            start_interval: 1s")
        lines.append("            interval: 5s")
        lines.append("            timeout: 1s")
        lines.append("            retries: 5")

    # API service
    lines.append("    langgraph-api:")
    lines.append("        ports:")
    lines.append(f'            - "{port}:8000"')

    if debugger_port:
        lines.append(f'            - "{debugger_port}:5678"')

    lines.append("        depends_on:")
    lines.append("            langgraph-redis:")
    lines.append("                condition: service_healthy")

    if postgres_uri is None:
        lines.append("            langgraph-postgres:")
        lines.append("                condition: service_healthy")

    lines.append("        environment:")
    lines.append("            REDIS_URI: redis://langgraph-redis:6379")
    lines.append(f"            POSTGRES_URI: {pg_uri}")

    if debugger_port:
        lines.append(f"            DEBUGGER_PORT: {debugger_port}")

    # Volumes
    if postgres_uri is None:
        lines.append("volumes:")
        lines.append("    langgraph-data:")
        lines.append("        driver: local")

    return "\n".join(lines)

