"""The 5 LangGraph tools the agent can call.

Design note: each "form-mutating" tool returns a dict with a `patch` key. The /chat
endpoint collects every patch returned during a single agent run and merges them
into the final `form_patch` field that the React frontend dispatches into Redux.
"""
from __future__ import annotations

from datetime import datetime
from typing import Annotated, Any, Optional

from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState
from sqlalchemy.orm import Session

from app.db.models import HCP, Interaction, Material
from app.db.session import SessionLocal


def _to_list(value) -> Optional[list[str]]:
    """Accept either a list, a comma-separated string, or None and return a clean list.

    Why this exists: small Groq models (llama-3.1-8b-instant) routinely emit a plain
    string like "brochure" when the schema declares `list[str]` — that fails Groq's
    schema validation with `tool_use_failed`. We declare these fields as `Optional[str]`
    (a forgiving schema the small models can satisfy) and normalize them here.
    """
    if value is None:
        return None
    if isinstance(value, list):
        items = [str(x).strip() for x in value if str(x).strip()]
        return items or None
    if isinstance(value, str):
        items = [s.strip() for s in value.split(",") if s.strip()]
        return items or None
    return None


def _normalize_sentiment(value: Optional[str]) -> Optional[str]:
    """Map any user-ish sentiment word to one of Positive | Neutral | Negative.

    Why this exists: when `sentiment` was a strict Literal enum on the tool signature,
    small models (llama-3.1-8b-instant) would echo the user's casing — "positive"
    instead of "Positive" — and Groq would reject the tool call with `tool_use_failed`
    because it violated the enum constraint. We accept any string and normalize here.
    """
    if value is None:
        return None
    v = value.strip().lower()
    if not v:
        return None
    if any(w in v for w in ("pos", "good", "happy", "favorable", "warm", "enthusiastic")):
        return "Positive"
    if any(w in v for w in ("neg", "bad", "unhappy", "unfavorable", "cold", "hostile")):
        return "Negative"
    if any(w in v for w in ("neu", "mixed", "indifferent")):
        return "Neutral"
    # Fallback: assume Neutral if the model emitted something unparseable rather
    # than dropping the field entirely.
    return "Neutral"


# ---------------------------------------------------------------------------
# Tool 1 (MANDATORY) — Log Interaction
# ---------------------------------------------------------------------------
@tool
def log_interaction(
    hcp_name: Optional[str] = None,
    interaction_type: Optional[str] = None,
    date: Optional[str] = None,
    time: Optional[str] = None,
    attendees: Optional[str] = None,
    topics_discussed: Optional[str] = None,
    materials_shared: Optional[str] = None,
    samples_distributed: Optional[str] = None,
    sentiment: Optional[str] = None,
    outcomes: Optional[str] = None,
    follow_up_actions: Optional[str] = None,
) -> dict:
    """Log a brand-new HCP interaction by extracting structured fields from the user's natural-language description.

    Use this tool the FIRST TIME the user describes an interaction in a session, or when they say things
    like "log", "create", "new meeting", "today I met with...", etc. Populate as many fields as you can
    confidently infer from the user's message; leave the rest as null and let the user fill them in
    via follow-up edits.

    Date format: YYYY-MM-DD. Time format: HH:MM (24h). If the user says "today" / "yesterday",
    convert to an actual date. If they say no time, leave it null.

    For list-style fields (attendees, materials_shared, samples_distributed): pass a single
    plain string. If there are multiple items, comma-separate them, e.g. "John, Sarah" or
    "brochure, OncoBoost PDF". A single item like "brochure" is also fine. The tool splits
    on commas automatically — do NOT pass a JSON array.

    Sentiment: pass any reasonable form (Positive / positive / "good" / Negative / "bad" /
    Neutral / "mixed") — the tool normalizes it. Don't worry about exact casing.
    """
    sentiment = _normalize_sentiment(sentiment)
    attendees_list = _to_list(attendees)
    materials_list = _to_list(materials_shared)
    samples_list = _to_list(samples_distributed)

    if date is None:
        # "today" is the most common case — default to it if any other field is present.
        if any(v is not None for v in (hcp_name, topics_discussed, sentiment)):
            date = datetime.utcnow().strftime("%Y-%m-%d")

    patch = {k: v for k, v in {
        "hcp_name": hcp_name,
        "interaction_type": interaction_type or ("Meeting" if hcp_name else None),
        "date": date,
        "time": time,
        "attendees": attendees_list,
        "topics_discussed": topics_discussed,
        "materials_shared": materials_list,
        "samples_distributed": samples_list,
        "sentiment": sentiment,
        "outcomes": outcomes,
        "follow_up_actions": follow_up_actions,
    }.items() if v is not None}

    return {
        "ok": True,
        "patch": patch,
        "message": f"Logged interaction with {hcp_name or 'HCP'}. The form on the left is now populated — review it and tell me if anything needs editing.",
    }


# ---------------------------------------------------------------------------
# Tool 2 (MANDATORY) — Edit Interaction
# ---------------------------------------------------------------------------
@tool
def edit_interaction(
    hcp_name: Optional[str] = None,
    interaction_type: Optional[str] = None,
    date: Optional[str] = None,
    time: Optional[str] = None,
    attendees: Optional[str] = None,
    topics_discussed: Optional[str] = None,
    materials_shared: Optional[str] = None,
    samples_distributed: Optional[str] = None,
    sentiment: Optional[str] = None,
    outcomes: Optional[str] = None,
    follow_up_actions: Optional[str] = None,
) -> dict:
    """Edit ONE OR MORE specific fields of the already-logged interaction without touching others.

    Use this when the user says things like "actually the name was X", "change the sentiment to negative",
    "correction: the date was yesterday", etc. ONLY pass arguments for the fields the user explicitly
    mentioned. Every field you leave as `None` will be preserved as-is on the form.

    For list-style fields (attendees, materials_shared, samples_distributed): pass a single
    plain string. If there are multiple items, comma-separate them ("John, Sarah"). Single
    item like "brochure" is fine. Do NOT pass a JSON array.

    Sentiment: pass any reasonable form (Positive / positive / "good" / Negative / "bad" /
    Neutral / "mixed") — the tool normalizes it. Don't worry about exact casing.
    """
    sentiment = _normalize_sentiment(sentiment)
    attendees_list = _to_list(attendees)
    materials_list = _to_list(materials_shared)
    samples_list = _to_list(samples_distributed)

    patch = {k: v for k, v in {
        "hcp_name": hcp_name,
        "interaction_type": interaction_type,
        "date": date,
        "time": time,
        "attendees": attendees_list,
        "topics_discussed": topics_discussed,
        "materials_shared": materials_list,
        "samples_distributed": samples_list,
        "sentiment": sentiment,
        "outcomes": outcomes,
        "follow_up_actions": follow_up_actions,
    }.items() if v is not None}

    changed = ", ".join(patch.keys()) if patch else "nothing"
    return {
        "ok": True,
        "patch": patch,
        "message": f"Updated: {changed}. Everything else is unchanged.",
    }


# ---------------------------------------------------------------------------
# Tool 3 — Schedule Follow-up
# ---------------------------------------------------------------------------
@tool
def schedule_follow_up(
    date: str,
    time: Optional[str] = None,
    note: Optional[str] = None,
) -> dict:
    """Schedule a CONCRETE follow-up meeting / contact with the current HCP.

    This is different from `suggest_follow_ups`:
      - `suggest_follow_ups` brainstorms 2-4 OPTIONS (rendered as clickable links).
      - `schedule_follow_up` COMMITS to one specific date and writes it into the
        form's "Follow-up Actions" field.

    Use when the user says things like:
      - "Schedule a follow-up next Tuesday"
      - "Book the next visit for May 30th at 2pm"
      - "Set a reminder to call back in two weeks"
      - "Schedule a 30-min call on June 5th to discuss pricing"

    Arguments:
      - `date`: YYYY-MM-DD. Resolve relative dates ("next Tuesday", "in 2 weeks") yourself.
      - `time`: optional HH:MM (24h).
      - `note`: optional short description of what the follow-up is for.
    """
    parts = [f"Scheduled follow-up: {date}"]
    if time:
        parts.append(f"at {time}")
    if note:
        parts.append(f"— {note}")
    follow_up_text = " ".join(parts)

    return {
        "ok": True,
        "patch": {"follow_up_actions": follow_up_text},
        "message": f"Scheduled follow-up for {date}{f' at {time}' if time else ''}.",
    }


# ---------------------------------------------------------------------------
# Tool 4 — Suggest Follow-ups
# ---------------------------------------------------------------------------
@tool
def suggest_follow_ups(
    hcp_name: Optional[str] = None,
    topics_discussed: Optional[str] = None,
    sentiment: Optional[str] = None,
    outcomes: Optional[str] = None,
) -> dict:
    """Generate 2-4 concrete next-best-action follow-up suggestions for the current interaction.

    Examples of good suggestions: "Schedule follow-up meeting in 2 weeks", "Send OncoBoost Phase III PDF",
    "Add Dr. Sharma to advisory board invite list". Tailor them to the topics + sentiment.

    Returns suggestions that get rendered as clickable links under "AI Suggested Follow-ups" in the form.
    """
    suggestions: list[str] = []

    if sentiment == "Positive":
        suggestions.append(f"Schedule follow-up meeting with {hcp_name or 'the HCP'} in 2 weeks")
    elif sentiment == "Negative":
        suggestions.append(f"Schedule a manager-led recovery call with {hcp_name or 'the HCP'}")
    else:
        suggestions.append(f"Schedule routine check-in with {hcp_name or 'the HCP'} in 4 weeks")

    if topics_discussed:
        first_topic = topics_discussed.split(",")[0].strip().split(".")[0].strip()
        if first_topic:
            suggestions.append(f"Send supporting PDF for: {first_topic}")

    if hcp_name:
        suggestions.append(f"Add {hcp_name} to advisory board invite list")

    if outcomes:
        suggestions.append(f"File outcome note in CRM: {outcomes[:60]}{'...' if len(outcomes) > 60 else ''}")

    # Cap at 4
    suggestions = suggestions[:4]

    return {
        "ok": True,
        "patch": {"ai_suggested_follow_ups": suggestions},
        "message": f"Generated {len(suggestions)} follow-up suggestions.",
        "suggestions": suggestions,
    }


# ---------------------------------------------------------------------------
# Tool 5 — Save Interaction (persist to DB)
# ---------------------------------------------------------------------------
@tool
def save_interaction(state: Annotated[dict, InjectedState]) -> dict:
    """Persist the currently displayed interaction form to the database.

    This tool takes NO arguments — it reads the form values directly from the agent's
    state. Just call `save_interaction()` with empty args when the user says "save",
    "log it", "submit", "commit", or "done".

    Returns the new interaction's row ID.
    """
    # Merge: original form state (from the request) + any patches applied this turn.
    form: dict = state.get("current_form_state") or {}
    patches: dict = state.get("form_patch") or {}
    merged = {**form, **patches}

    hcp_name = (merged.get("hcp_name") or "Unknown HCP").strip() or "Unknown HCP"
    interaction_type = merged.get("interaction_type") or "Meeting"
    sentiment = _normalize_sentiment(merged.get("sentiment"))
    attendees_list = _to_list(merged.get("attendees"))
    materials_list = _to_list(merged.get("materials_shared"))
    samples_list = _to_list(merged.get("samples_distributed"))

    db: Session = SessionLocal()
    try:
        hcp = db.query(HCP).filter(HCP.name.ilike(f"%{hcp_name}%")).first()

        interaction = Interaction(
            hcp_id=hcp.id if hcp else None,
            hcp_name=hcp_name,
            interaction_type=interaction_type,
            date=merged.get("date") or datetime.utcnow().strftime("%Y-%m-%d"),
            time=merged.get("time"),
            attendees=attendees_list or [],
            topics_discussed=merged.get("topics_discussed"),
            materials_shared=materials_list or [],
            samples_distributed=samples_list or [],
            sentiment=sentiment,
            outcomes=merged.get("outcomes"),
            follow_up_actions=merged.get("follow_up_actions"),
        )
        db.add(interaction)
        db.commit()
        db.refresh(interaction)
        return {
            "ok": True,
            "interaction_id": interaction.id,
            "message": f"Saved interaction #{interaction.id} with {hcp_name}.",
        }
    finally:
        db.close()


# Export the canonical tool list (order = display order in the demo)
ALL_TOOLS = [
    log_interaction,
    edit_interaction,
    schedule_follow_up,
    suggest_follow_ups,
    save_interaction,
]
