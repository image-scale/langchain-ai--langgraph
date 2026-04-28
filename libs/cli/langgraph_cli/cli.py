"""CLI commands for LangGraph."""

from __future__ import annotations

import json
import os
import sys
from contextlib import contextmanager
from typing import Any, Dict, Iterator, Optional, Tuple

import click


@click.group()
def cli():
    """LangGraph CLI."""
    pass


@cli.command()
@click.argument("config_path", type=click.Path(exists=True), default="langgraph.json")
def build(config_path: str):
    """Build the LangGraph application."""
    click.echo(f"Building from {config_path}")


@cli.command()
@click.argument("config_path", type=click.Path(exists=True), default="langgraph.json")
@click.option("--port", "-p", default=8123, help="Port to run on")
def dev(config_path: str, port: int):
    """Run the LangGraph application in development mode."""
    click.echo(f"Running dev server on port {port}")


@cli.command()
@click.argument("config_path", type=click.Path(exists=True), default="langgraph.json")
def up(config_path: str):
    """Start the LangGraph application."""
    click.echo(f"Starting from {config_path}")


@cli.command()
def down():
    """Stop the LangGraph application."""
    click.echo("Stopping...")


def prepare_args_and_stdin(
    args: Tuple[str, ...],
    stdin: Optional[str] = None,
) -> Tuple[list, Optional[str]]:
    """Prepare arguments and stdin for subprocess call."""
    cmd_args = list(args)
    return cmd_args, stdin


def _call_host_backend_with_optional_tenant(
    client: Any,
    method: str,
    *args: Any,
    tenant_id: Optional[str] = None,
    **kwargs: Any,
) -> Any:
    """Call host backend method with optional tenant ID."""
    if tenant_id:
        kwargs["tenant_id"] = tenant_id
    return getattr(client, method)(*args, **kwargs)


@contextmanager
def _docker_config_for_token(token: str) -> Iterator[str]:
    """Context manager to temporarily configure Docker auth."""
    import tempfile

    config = {
        "auths": {
            "registry.example.com": {
                "auth": token
            }
        }
    }

    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        json.dump(config, f)
        config_path = f.name

    try:
        yield config_path
    finally:
        os.unlink(config_path)


def _normalize_image_name(name: str) -> str:
    """Normalize a Docker image name."""
    # Remove any tag
    if ":" in name:
        name = name.split(":")[0]
    # Ensure proper format
    if "/" not in name:
        name = f"library/{name}"
    return name.lower()


def _normalize_image_tag(tag: str) -> str:
    """Normalize a Docker image tag."""
    # Remove any leading 'v'
    if tag.startswith("v"):
        tag = tag[1:]
    return tag.lower()


def _parse_env_from_config(config: Dict[str, Any]) -> Dict[str, str]:
    """Parse environment variables from config."""
    env = config.get("env", {})
    if isinstance(env, str):
        # It's an env file path, not a dict
        return {}
    if isinstance(env, dict):
        return {k: str(v) for k, v in env.items()}
    return {}


if __name__ == "__main__":
    cli()
