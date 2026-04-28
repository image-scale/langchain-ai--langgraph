"""CLI templates for creating new projects."""

from __future__ import annotations

from typing import Dict

# Template configurations
TEMPLATE_ID_TO_CONFIG: Dict[str, Dict] = {
    "new-langgraph-project-python": {
        "name": "New LangGraph Project (Python)",
        "language": "python",
        "description": "A new LangGraph project in Python",
    },
    "new-langgraph-project-js": {
        "name": "New LangGraph Project (JavaScript)",
        "language": "javascript",
        "description": "A new LangGraph project in JavaScript",
    },
    "react-agent": {
        "name": "ReAct Agent",
        "language": "python",
        "description": "A ReAct agent template",
    },
    "chatbot": {
        "name": "Chatbot",
        "language": "python",
        "description": "A simple chatbot template",
    },
}
