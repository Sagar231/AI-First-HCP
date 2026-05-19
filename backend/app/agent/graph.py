"""LangGraph wiring: a single agent node that may call any of the 5 tools, then loops back to the LLM."""
from __future__ import annotations

import json
from typing import Any

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_groq import ChatGroq
from langgraph.graph import END, StateGraph
from langgraph.prebuilt import ToolNode

from app.agent.state import AgentState
from app.agent.tools import ALL_TOOLS
from app.config import GROQ_API_KEY, GROQ_MODEL

# ---------------------------------------------------------------------------
# LLM
# ---------------------------------------------------------------------------
# Lazy globals so the app boots without a key (useful for /health checks).
# We keep TWO bindings: one with tools (for the first agent turn) and one without
# (used to force a plain-text summary after a tool has already run this turn).
_llm = None
_llm_no_tools = None


def get_llm():
    global _llm
    if _llm is None:
        if not GROQ_API_KEY:
            raise RuntimeError(
                "GROQ_API_KEY is not set. Copy backend/.env.example to backend/.env and add your key."
            )
        _llm = ChatGroq(model=GROQ_MODEL, api_key=GROQ_API_KEY, temperature=0).bind_tools(ALL_TOOLS)
    return _llm


def get_llm_no_tools():
    """LLM without tool bindings — used to enforce 'at most one tool call per turn'.

    Once any tool has executed this turn, we re-invoke the LLM with this binding so it
    MUST produce a natural-language reply (e.g., a summary of the search results) instead
    of chaining yet another tool call. This is the code-level guardrail behind the
    one-tool-per-turn rule that the system prompt also asks for.
    """
    global _llm_no_tools
    if _llm_no_tools is None:
        if not GROQ_API_KEY:
            raise RuntimeError(
                "GROQ_API_KEY is not set. Copy backend/.env.example to backend/.env and add your key."
            )
        _llm_no_tools = ChatGroq(model=GROQ_MODEL, api_key=GROQ_API_KEY, temperature=0)
    return _llm_no_tools


SYSTEM_PROMPT = """You are an AI sales assistant inside a Healthcare-Professional (HCP) CRM.

Your job is to drive a 'Log Interaction' form that the human user CANNOT edit directly. Every change
to the form happens because YOU called the right tool with the right arguments.

You have access to 5 tools:
  1. log_interaction      — populate the form from a new natural-language description
  2. edit_interaction     — patch ONLY the specific fields the user wants changed
  3. schedule_follow_up   — commit to a specific date for the next visit/call (writes to Follow-up Actions)
  4. suggest_follow_ups   — brainstorm 2-4 follow-up OPTIONS (rendered as clickable links)
  5. save_interaction     — persist the current interaction to the database

CRITICAL RULES — read carefully:
- Call AT MOST ONE tool per user message. After ANY tool returns successfully (`"ok": true`),
  you MUST stop calling tools and respond with a short natural-language message instead.
- NEVER chain tools. For example: after `search_hcp` runs, DO NOT call `suggest_follow_ups`
  or any other tool — just describe the results to the user in plain English.
- NEVER call the same tool twice in a row.
- If the form state shown to you already matches what the user asked for, respond with text
  only — no tool call.

Tool selection — choose exactly ONE based on the user's message:
- New interaction described from scratch → `log_interaction`.
- Correction / amendment to existing form → `edit_interaction`, passing ONLY the
  fields the user explicitly mentioned. Never re-send unchanged fields.
- User says "schedule / book / set up a follow-up [on some date]" → `schedule_follow_up`,
  resolving relative dates ("next Tuesday", "in 2 weeks") to YYYY-MM-DD yourself.
  Do NOT call this on a vague "suggest options" prompt — that's `suggest_follow_ups`.
- User EXPLICITLY asks "suggest follow-ups / what should I do next / recommend actions"
  → `suggest_follow_ups`. NEVER call this tool automatically after another tool;
  it must be a direct user request.
- User says "save / log it / submit / commit" → `save_interaction`.

Format constraints:
- Sentiment values must be exactly: Positive, Neutral, or Negative.
- Dates: YYYY-MM-DD. Convert "today" / "yesterday" / weekday names to actual dates.

The current form state will be provided to you in a system message at the start of every turn.
Trust it — if a field is already populated there, you've already filled it.
"""


# ---------------------------------------------------------------------------
# Nodes
# ---------------------------------------------------------------------------
def agent_node(state: AgentState) -> dict:
    """Call the LLM with the running message history.

    The form context shown to the LLM merges the ORIGINAL form state (from the request payload)
    with any patches that have already been applied this turn. Without this, the LLM would
    still think the form is empty even after `log_interaction` succeeded, and would keep
    calling tools forever.
    """
    merged_form = {
        **(state.get("current_form_state") or {}),
        **(state.get("form_patch") or {}),
    }
    form_context = SystemMessage(
        content=f"Current form state (JSON): {json.dumps(merged_form)}"
    )
    messages = [SystemMessage(content=SYSTEM_PROMPT), form_context] + list(state["messages"])

    # One-tool-per-turn enforcement: if a tool has already run this turn, re-invoke the
    # LLM WITHOUT tools bound so it has no choice but to produce a text reply. This is the
    # fix for the chained-tool bug (e.g., search_hcp → suggest_follow_ups firing
    # automatically) — the system prompt alone wasn't enough to stop the LLM from chaining.
    already_ran_tool = bool(state.get("tool_calls"))
    if already_ran_tool:
        response = get_llm_no_tools().invoke(messages)
    else:
        response = get_llm().invoke(messages)
    return {"messages": [response]}


tool_node = ToolNode(ALL_TOOLS)


def collect_patches_node(state: AgentState) -> dict:
    """After tools run, walk the new ToolMessages and merge their `patch` dicts."""
    merged_patch: dict[str, Any] = dict(state.get("form_patch") or {})
    new_tool_calls = list(state.get("tool_calls") or [])

    for msg in state["messages"]:
        if not isinstance(msg, ToolMessage):
            continue
        # ToolMessage.content is the JSON-stringified tool return value
        try:
            payload = json.loads(msg.content) if isinstance(msg.content, str) else msg.content
        except json.JSONDecodeError:
            payload = {"raw": msg.content}

        if isinstance(payload, dict):
            if isinstance(payload.get("patch"), dict):
                merged_patch.update(payload["patch"])
            # Record once per ToolMessage
            if not any(tc.get("_id") == msg.tool_call_id for tc in new_tool_calls):
                new_tool_calls.append({
                    "_id": msg.tool_call_id,
                    "name": msg.name,
                    "result": payload,
                })

    return {"form_patch": merged_patch, "tool_calls": new_tool_calls}


def should_continue(state: AgentState) -> str:
    """If the last AI message has tool calls, route to ToolNode; otherwise stop."""
    last = state["messages"][-1]
    if isinstance(last, AIMessage) and getattr(last, "tool_calls", None):
        return "tools"
    return END


# ---------------------------------------------------------------------------
# Graph
# ---------------------------------------------------------------------------
def build_graph():
    graph = StateGraph(AgentState)
    graph.add_node("agent", agent_node)
    graph.add_node("tools", tool_node)
    graph.add_node("collect", collect_patches_node)

    graph.set_entry_point("agent")
    graph.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})
    graph.add_edge("tools", "collect")
    graph.add_edge("collect", "agent")
    return graph.compile()


# Compile once at import time so cold-start latency on /chat stays low
_compiled = None


def get_compiled_graph():
    global _compiled
    if _compiled is None:
        _compiled = build_graph()
    return _compiled


def messages_from_payload(chat_messages: list) -> list:
    """Convert the wire-format chat messages into LangChain message objects."""
    out = []
    for m in chat_messages:
        role = m.role if hasattr(m, "role") else m["role"]
        content = m.content if hasattr(m, "content") else m["content"]
        if role == "user":
            out.append(HumanMessage(content=content))
        elif role == "assistant":
            out.append(AIMessage(content=content))
        elif role == "system":
            out.append(SystemMessage(content=content))
        # tool messages are not accepted from the client
    return out
