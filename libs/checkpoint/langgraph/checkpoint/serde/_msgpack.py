"""Msgpack utilities and types."""

from __future__ import annotations

import os
from typing import Sequence, Tuple, Type, Union

# Type for allowed msgpack modules
AllowedMsgpackModules = Union[
    bool,  # True = allow all unregistered, False = use default
    None,  # Strict mode - block unregistered
    Sequence[Union[Type, Tuple[str, str]]],  # List of allowed (module, name) pairs
]

# Environment variable to enable strict mode
STRICT_MSGPACK_ENABLED = os.environ.get("LANGGRAPH_STRICT_MSGPACK", "").lower() in (
    "1",
    "true",
    "yes",
)

# Safe types that don't need allowlisting
SAFE_TYPES = frozenset(
    [
        # Standard library
        "datetime.datetime",
        "datetime.date",
        "datetime.time",
        "datetime.timezone",
        "datetime.timedelta",
        "uuid.UUID",
        "decimal.Decimal",
        "pathlib.Path",
        "pathlib.PosixPath",
        "pathlib.WindowsPath",
        "ipaddress.IPv4Address",
        "ipaddress.IPv6Address",
        "re.Pattern",
        "collections.deque",
        "zoneinfo.ZoneInfo",
        # LangChain core types
        "langchain_core.messages.human.HumanMessage",
        "langchain_core.messages.ai.AIMessage",
        "langchain_core.messages.system.SystemMessage",
        "langchain_core.messages.chat.ChatMessage",
        "langchain_core.messages.function.FunctionMessage",
        "langchain_core.messages.tool.ToolMessage",
        "langchain_core.documents.base.Document",
        # LangGraph store types
        "langgraph.store.base.Item",
    ]
)
