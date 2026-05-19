# AI-First HCP CRM — Log Interaction Screen

An AI-driven "Log Interaction" screen for a Healthcare-Professional (HCP) CRM.
The user **never types into the form on the left** — everything is filled in by an
**LLM-backed LangGraph agent** on the right, via tool calls dispatched into Redux.

| Layer        | Tech                                                              |
| ------------ | ----------------------------------------------------------------- |
| Frontend     | React 18 + Vite + Redux Toolkit + TailwindCSS + Google Inter font |
| Backend      | FastAPI + SQLAlchemy + SQLite (swap to Postgres/MySQL via env)    |
| Agent        | **LangGraph** `StateGraph` with `ToolNode`                        |
| LLM          | **Groq `llama-3.3-70b-versatile`** via `langchain-groq`           |
| Tools (5)    | log_interaction, edit_interaction, search_hcp, suggest_follow_ups, save_interaction |

> **LLM note:** the assignment doc named `gemma2-9b-it`, but Groq decommissioned that model on
> **2025-10-08** ([Groq deprecation page](https://console.groq.com/docs/deprecations)) — requests
> to it now return `model_decommissioned`. This project uses `llama-3.3-70b-versatile`, which the
> spec explicitly lists as an acceptable alternative ("you may also consider llama-3.3-70b-versatile
> for context"). Override with `GROQ_MODEL` in `.env` if you'd like to try a different Groq model.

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

1. Calls `ChatGroq(model=GROQ_MODEL)` — default `llama-3.3-70b-versatile` — bound with all 5 tools.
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
| 3   | `search_hcp`          | DB lookup by name/specialty                                          | added     |
| 4   | `suggest_follow_ups`  | Generates the "AI Suggested Follow-ups" list at the bottom of the form | added   |
| 5   | `save_interaction`    | Persists the current interaction to the DB                           | added     |

---

## Example prompts to demo

1. **Log Interaction** — `"Today I met with Dr. Smith and discussed Product X efficacy. The sentiment was positive and I shared the brochure."`
2. **Edit Interaction** — `"Sorry, the name was actually Dr. John and the sentiment was negative."`
3. **Search HCP** — `"Find oncologists in our database."`
4. **Suggest Follow-ups** — `"Suggest some follow-ups for this interaction."`
5. **Save Interaction** — `"Save this interaction."`

---

## Notes for the reviewer

- **LLM model deviation from the spec:** the assignment named `gemma2-9b-it`, but Groq
  decommissioned that model on **2025-10-08** (see [Groq's deprecation page](https://console.groq.com/docs/deprecations)).
  Any request to `gemma2-9b-it` now returns `model_decommissioned`. We use
  `llama-3.3-70b-versatile` — which the assignment doc explicitly lists as an alternative
  ("you may also consider llama-3.3-70b-versatile for context") and which Groq still serves.
  Override via `GROQ_MODEL` in `.env` if you prefer the lighter `llama-3.1-8b-instant`
  (Groq's official replacement for Gemma 2 9B).
- **Database** is SQLite for zero-setup. Swap to Postgres/MySQL by changing `DATABASE_URL` in `.env`; the SQLAlchemy models are portable.
- The `.env` file is NOT checked in. Copy `.env.example` and add your own Groq key.
- No human-written code: this project was generated with Claude as required by the spec.
- See `DEMO_SCRIPT.md` for the walkthrough recording outline.
