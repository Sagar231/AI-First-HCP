# AI-First HCP CRM — Log Interaction Screen

An AI-driven "Log Interaction" screen for a Healthcare-Professional (HCP) CRM.
The user **never types into the form on the left** — everything is filled in by an
**LLM-backed LangGraph agent** on the right, via tool calls dispatched into Redux.

| Layer        | Tech                                                              |
| ------------ | ----------------------------------------------------------------- |
| Frontend     | React 18 + Vite + Redux Toolkit + TailwindCSS + Google Inter font |
| Backend      | FastAPI + SQLAlchemy + SQLite (swap to Postgres/MySQL via env)    |
| Agent        | **LangGraph** `StateGraph` with `ToolNode`                        |
| LLM          | **Groq `llama-3.1-8b-instant`** via `langchain-groq`              |
| Tools (5)    | log_interaction, edit_interaction, schedule_follow_up, suggest_follow_ups, save_interaction |

> **LLM note (important).** The assignment doc named `gemma2-9b-it` as the primary model and
> `llama-3.3-70b-versatile` as the listed alternative ("for context"). Both have issues today:
>
> - `gemma2-9b-it` was **decommissioned by Groq on 2025-10-08**
>   ([deprecation page](https://console.groq.com/docs/deprecations)) — requests now return
>   `model_decommissioned`.
> - `llama-3.3-70b-versatile` works, but burns through Groq's free-tier daily token cap
>   (100k TPD) in a handful of demo runs, and intermittently emits malformed tool calls
>   that Groq rejects with `tool_use_failed`.
>
> So we default to **`llama-3.1-8b-instant`** — Groq's documented drop-in replacement for
> `gemma2-9b-it`: same parameter class, same "instant" tier, same tool-call API, much higher
> rate limits, and far more reliable tool-call formatting. To run the spec's named alternative
> instead, set `GROQ_MODEL=llama-3.3-70b-versatile` in `backend/.env`.

---

## Repo layout

```
assignment-19may/
├── backend/
│   ├── app/
│   │   ├── agent/         ← LangGraph state, tools, graph
│   │   ├── db/            ← SQLAlchemy models, session, seed
│   │   ├── routers/       ← /chat, /interactions, /hcps, /materials
│   │   ├── config.py
│   │   ├── main.py        ← FastAPI app
│   │   └── schemas.py
│   ├── .env.example
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/    ← InteractionForm, AIAssistantPanel
│   │   ├── store/         ← interactionSlice, chatSlice
│   │   ├── services/api.js
│   │   ├── App.jsx, main.jsx, index.css
│   ├── .env.example
│   ├── index.html
│   ├── package.json
│   ├── tailwind.config.js, postcss.config.js, vite.config.js
└── DEMO_SCRIPT.md         ← walkthrough script for the 10-15 min recording
```

---

## Setup & run

### 1. Backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# Open .env and put your Groq API key in GROQ_API_KEY=...
# Get a free key at https://console.groq.com

uvicorn app.main:app --reload --port 8000
```

- The SQLite DB (`hcp_crm.db`) is created and seeded automatically on first boot.
- Visit `http://localhost:8000/docs` for the auto-generated Swagger UI.

### 2. Frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the URL Vite prints (default `http://localhost:5173`).

---

## How it works

**The user types in the right panel only.** The chat input fires `POST /chat` with the
running conversation and the current form state. The FastAPI route invokes a compiled
LangGraph (`agent → tools → collect → agent`) that:

1. Calls `ChatGroq(model=GROQ_MODEL)` — default `llama-3.1-8b-instant` — bound with all 5 tools.
2. Lets the LLM decide which tool(s) to call and with what arguments (this is where the
   extraction happens — the LLM fills the tool's typed Python args from natural language).
3. Tools return `{patch: {...}}` payloads that get merged into a single `form_patch`.
4. The frontend dispatches `applyPatch(form_patch)` into Redux, re-rendering the left form.

The left form is intentionally `readOnly`/`disabled` so the only way to mutate it is via
the assistant — matching the assignment's hard rule.

---

## The 5 LangGraph tools

| #   | Tool                  | Purpose                                                              | Required? |
| --- | --------------------- | -------------------------------------------------------------------- | --------- |
| 1   | `log_interaction`     | LLM extracts HCP name, date, sentiment, materials, etc. → form patch | ✅ spec   |
| 2   | `edit_interaction`    | LLM patches ONLY the fields mentioned in a correction prompt         | ✅ spec   |
| 3   | `schedule_follow_up`  | Commits to a specific date for the next visit; writes to Follow-up Actions | added |
| 4   | `suggest_follow_ups`  | Brainstorms 2-4 next-best-action options as clickable links          | added     |
| 5   | `save_interaction`    | Persists the current interaction to the DB                           | added     |

---

## Example prompts to demo

1. **Log Interaction** — `"Today I met with Dr. Smith and discussed Product X efficacy. The sentiment was positive and I shared the brochure."`
2. **Edit Interaction** — `"Sorry, the name was actually Dr. John and the sentiment was negative."`
3. **Schedule Follow-up** — `"Schedule a follow-up next Tuesday at 2pm to discuss pricing."`
4. **Suggest Follow-ups** — `"Suggest some follow-ups for this interaction."`
5. **Save Interaction** — `"Save this interaction."`

---

## Notes for the reviewer

- **LLM:** `llama-3.1-8b-instant` — see the LLM note near the top of this README for the full
  reasoning chain (gemma2 decommissioned → 70B rate-limited and emits malformed tool calls →
  8B-instant is Groq's documented replacement for gemma2). Override with `GROQ_MODEL` in `.env`.
- **Graceful Groq errors:** `/chat` catches Groq's `RateLimitError`, `tool_use_failed`, and
  `model_decommissioned` failures and surfaces them as a one-line message in the chat panel
  instead of a raw stack trace — see `backend/app/routers/chat.py`.
- **One-tool-per-turn guardrail:** in addition to the system prompt instructing "at most one tool
  per user message", the agent re-invokes the LLM **without tool bindings** once any tool has run
  this turn. That forces a plain-text reply (e.g., a summary of search results) instead of letting
  the model chain another tool call.
- **Database** is SQLite for zero-setup. Swap to Postgres/MySQL by changing `DATABASE_URL` in `.env`; the SQLAlchemy models are portable.
- The `.env` file is NOT checked in. Copy `.env.example` and add your own Groq key.
- No human-written code: this project was generated with Claude as required by the spec.
- See `DEMO_SCRIPT.md` for the walkthrough recording outline.
