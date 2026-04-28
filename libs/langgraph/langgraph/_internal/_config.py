"""Configuration utilities for LangGraph."""

from __future__ import annotations

from contextlib import contextmanager
from typing import Any, Dict, Optional

# Type alias for config
RunnableConfig = Dict[str, Any]


def _is_not_empty(value: Any) -> bool:
    """Check if a value is not empty."""
    if value is None:
        return False
    if isinstance(value, (str, list, dict, tuple)):
        return bool(value)
    return True


def ensure_config(config: Optional[RunnableConfig] = None) -> RunnableConfig:
    """Ensure a config dict exists."""
    if config is None:
        return {}
    return config


def patch_configurable(
    config: RunnableConfig,
    **kwargs: Any,
) -> RunnableConfig:
    """Patch the configurable section of a config."""
    result = dict(config)
    configurable = dict(result.get("configurable", {}))
    configurable.update(kwargs)
    result["configurable"] = configurable
    return result


def get_async_callback_manager_for_config(config: RunnableConfig) -> Any:
    """Get async callback manager from config."""
    callbacks = config.get("callbacks")
    if callbacks is not None:
        return callbacks
    return None


@contextmanager
def patch_config(config: RunnableConfig, **kwargs):
    """Context manager to temporarily patch config."""
    yield patch_configurable(config, **kwargs)


__all__ = [
    "_is_not_empty",
    "ensure_config",
    "get_async_callback_manager_for_config",
    "patch_config",
    "patch_configurable",
]
