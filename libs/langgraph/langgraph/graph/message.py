"""LangGraph message handling."""

from __future__ import annotations

import warnings
from typing import Any, Dict, List, Sequence, Type, TypedDict, Union


# Define BaseMessage locally to avoid langchain_core dependency
class BaseMessage:
    """Base class for messages."""
    id: Any = None
    content: Any = None

    def __init__(self, content: Any = None, id: Any = None, **kwargs):
        self.content = content
        self.id = id
        for k, v in kwargs.items():
            setattr(self, k, v)


# Sentinel for removing all messages
REMOVE_ALL_MESSAGES = object()


def add_messages(
    left: Sequence[BaseMessage],
    right: Union[BaseMessage, Sequence[BaseMessage]],
) -> List[BaseMessage]:
    """Add messages to a list, handling deduplication by ID."""
    if isinstance(right, BaseMessage):
        right = [right]

    result = list(left)
    existing_ids = {getattr(m, "id", None) for m in result if getattr(m, "id", None)}

    for msg in right:
        msg_id = getattr(msg, "id", None)
        if msg_id and msg_id in existing_ids:
            # Replace existing message with same ID
            for i, existing in enumerate(result):
                if getattr(existing, "id", None) == msg_id:
                    result[i] = msg
                    break
        else:
            result.append(msg)
            if msg_id:
                existing_ids.add(msg_id)

    return result


def push_message(
    messages: Sequence[BaseMessage],
    message: BaseMessage,
) -> List[BaseMessage]:
    """Push a message to the list."""
    return list(messages) + [message]


class MessagesState(TypedDict):
    """State that includes a messages list."""

    messages: List[BaseMessage]


class MessageGraph:
    """Deprecated: Use StateGraph with MessagesState instead."""

    def __init__(self) -> None:
        warnings.warn(
            "MessageGraph is deprecated. Use StateGraph with MessagesState instead.",
            DeprecationWarning,
            stacklevel=2,
        )


__all__ = [
    "MessageGraph",
    "MessagesState",
    "REMOVE_ALL_MESSAGES",
    "add_messages",
    "push_message",
]
