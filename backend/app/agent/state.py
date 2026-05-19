"""Shared state for the LangGraph agent."""
from typing import Annotated, Any, TypedDict

from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    """Graph state passed between nodes.

    `messages` is the LangGraph reducer-managed message list (system + user + AI + tool).
    `current_form_state` is the snapshot of the React/Redux form when the user hit Send;
    tools read it to make context-aware patches (especially edit_interaction).
    `form_patch` accumulates the patch to apply on the frontend.
    `tool_calls` records every tool the agent invoked (handy for the demo + debugging).
    """

    messages: Annotated[list, add_messages]
    current_form_state: dict[str, Any]
    form_patch: dict[str, Any]
    tool_calls: list[dict[str, Any]]
