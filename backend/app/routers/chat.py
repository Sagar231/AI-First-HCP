"""POST /chat — the single entry point the frontend uses to talk to the LangGraph agent."""
import time

from fastapi import APIRouter, HTTPException

from app.agent.graph import get_compiled_graph, messages_from_payload
from app.schemas import ChatRequest, ChatResponse, ToolCallRecord

router = APIRouter()

# Cap chat history sent to the LLM. The form state in the system message already tells
# the LLM "what's on the form right now," so a long history is just noise — and worse,
# it can poison answers (the model echoes prior assistant responses instead of calling
# tools). 6 messages = roughly the last 3 turns of context.
MAX_HISTORY_MESSAGES = 6


def _friendly_groq_error(exc: Exception) -> str | None:
    """Map known Groq exception strings to one-line user-facing messages.

    Returns None if the exception doesn't look like a known Groq failure.
    Covers:
      - rate_limit_exceeded (daily token cap on free tier)
      - tool_use_failed (model emitted a malformed tool call — known llama-3.3-70b bug)
      - model_decommissioned (e.g., gemma2-9b-it after 2025-10-08)
    """
    name = type(exc).__name__
    s = str(exc)

    if name == "RateLimitError" or "rate_limit_exceeded" in s:
        return ("Groq rate limit reached for today. The free tier resets in a few hours, "
                "or switch GROQ_MODEL in backend/.env to a smaller model (e.g. llama-3.1-8b-instant).")
    if "tool_use_failed" in s:
        return ("The model produced a malformed tool call (known intermittent issue on "
                "larger Groq models). Please retry — or switch GROQ_MODEL to llama-3.1-8b-instant.")
    if "model_decommissioned" in s:
        return ("The configured Groq model has been decommissioned. Update GROQ_MODEL in "
                "backend/.env (recommended: llama-3.1-8b-instant).")
    return None


def _invoke_with_retry(graph, payload, *, max_attempts: int = 2):
    """Run the graph; if Groq returns `tool_use_failed` once, retry once.

    Why this exists: small/medium Groq models occasionally emit slightly malformed
    tool calls (e.g., echoing the user's casing for an enum field). Groq sometimes
    succeeds on a retry because the sampling lands differently. We only retry the
    one specific error — anything else propagates immediately.
    """
    last_exc: Exception | None = None
    for attempt in range(max_attempts):
        try:
            return graph.invoke(payload, config={"recursion_limit": 50})
        except Exception as exc:
            last_exc = exc
            if "tool_use_failed" not in str(exc):
                raise
            if attempt + 1 < max_attempts:
                time.sleep(0.4)  # tiny backoff before retry
    # Exhausted retries — re-raise the last tool_use_failed.
    assert last_exc is not None
    raise last_exc


@router.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    try:
        # Always keep the latest user message; trim older history beyond the cap.
        trimmed = req.messages[-MAX_HISTORY_MESSAGES:] if len(req.messages) > MAX_HISTORY_MESSAGES else req.messages

        graph = get_compiled_graph()
        result = _invoke_with_retry(
            graph,
            {
                "messages": messages_from_payload(trimmed),
                "current_form_state": req.current_form_state.model_dump(exclude_none=True),
                "form_patch": {},
                "tool_calls": [],
            },
        )

        last = result["messages"][-1]
        assistant_text = getattr(last, "content", "") or ""

        tool_calls = [
            ToolCallRecord(name=tc["name"], args={}, result=tc.get("result", {}))
            for tc in result.get("tool_calls", [])
        ]

        return ChatResponse(
            assistant_message=assistant_text,
            form_patch=result.get("form_patch", {}) or {},
            tool_calls=tool_calls,
        )
    except RuntimeError as e:
        # Missing GROQ_API_KEY etc.
        raise HTTPException(503, str(e))
    except Exception as e:
        # Surface known Groq failures (rate limit, malformed tool call, decommissioned model)
        # as a clean ChatResponse so the user sees a useful message in the chat panel
        # instead of a raw stack trace.
        friendly = _friendly_groq_error(e)
        if friendly:
            return ChatResponse(
                assistant_message=f"⚠ {friendly}",
                form_patch={},
                tool_calls=[],
            )
        raise HTTPException(500, f"Agent error: {type(e).__name__}: {e}")
