# Video Recording Script — AI-First HCP CRM

Target length: 12 to 14 minutes.
Pacing note: the AI takes 2 to 5 seconds to respond to each chat prompt. Pause naturally while it thinks. Do not rush to fill silence.

---

Step 1 — Introduction

[On screen: VS Code open at the project root, with the README visible.]

Say:
"Hi, I am Divyanshi Saini. I am a Python developer and I also work on full-stack projects. This is my submission for the AI-First HCP CRM assignment. Let me walk you through what I built and how it works."

"The task was to build the Log Interaction screen for a Healthcare Professional CRM module. The key requirement is that the user must not fill the form by clicking or typing. Instead, the user describes the interaction in plain English to an AI assistant, and the assistant fills the form on their behalf using a LangGraph agent with multiple tools."

"For the stack, I used React with Redux Toolkit on the frontend, FastAPI with LangGraph on the backend, SQLite for the database, and Groq as the LLM provider. The original spec asked for gemma2-9b-it, but Groq has decommissioned that model. So I switched to llama-3.1-8b-instant, which is Groq's own documented replacement for it. It is faster and works well for tool calling."

---

Step 2 — Start the Backend

[On screen: open a fresh terminal at the project root.]

Say:
"First let me start the backend."

[Type the following commands one at a time.]

    cd backend
    source .venv/bin/activate
    uvicorn app.main:app --reload --port 8000

[Wait for the server to start. Once you see "Application startup complete", continue.]

Say:
"The backend is now running on port 8000. On startup, it automatically creates the SQLite database and seeds it with four HCPs and four marketing materials, so I do not have to set anything up manually."

---

Step 3 — Start the Frontend

[On screen: open a second terminal.]

Say:
"Now let me start the frontend in a separate terminal."

[Type the commands.]

    cd frontend
    npm run dev

[Wait for Vite to print the local URL.]

Say:
"Vite is running on port 5173. Let me open it in the browser."

---

Step 4 — Frontend Tour

[On screen: open localhost:5173 in the browser.]

Say:
"This is the Log Interaction screen. As you can see, on the left side there is the Interaction Details panel with all the form fields the spec asked for: HCP Name, Interaction Type, Date, Time, Attendees, Topics Discussed, Materials Shared, Samples Distributed, Sentiment, Outcomes, and Follow-up Actions."

"On the right side, there is the AI Assistant panel with a chat interface. The font is Google Inter as specified."

[Click into the HCP Name field and try to type.]

Say:
"Notice that the form fields on the left are read-only. I cannot type into them directly. The only way to fill this form is through the AI Assistant on the right. This matches the assignment requirement."

---

Step 5 — Tool 1: Log Interaction (Mandatory)

[On screen: focus on the chat input at the bottom right.]

Say:
"Now let me show the first mandatory tool, log_interaction. I will describe a brand new interaction in natural language."

[Type or paste this in the chat input.]

    Today I met with Dr. Smith and discussed Product X efficacy. Sentiment was positive and I shared the brochure.

[Press Enter and wait for the AI to respond, around 2 to 4 seconds.]

Say:
"Watch the left form. The AI extracted Dr. Smith as the HCP name, set today's date automatically, set Meeting as the interaction type, set sentiment to Positive, added Product X efficacy to topics discussed, and added the brochure to materials shared."

[Point at the small wrench icon under the AI reply.]

Say:
"This small chip below the AI's response confirms which tool was called. In this case, log_interaction."

---

Step 6 — Tool 2: Edit Interaction (Mandatory)

Say:
"Now let me show the second mandatory tool, edit_interaction. Imagine I made a mistake while logging. I will correct it just by talking to the AI."

[Type this in the chat input.]

    Sorry, the name was actually Dr. John and the sentiment was negative.

[Press Enter and wait.]

Say:
"Watch carefully. The HCP name has changed to Dr. John, and the sentiment has changed to Negative. But everything else on the form, the date, the topics, the materials, is exactly the same as before. This is the key behavior of edit_interaction. It patches only the fields I explicitly mentioned and leaves everything else untouched."

---

Step 7 — Tool 3: Schedule Follow-up

Say:
"Now the third tool, schedule_follow_up. This is one of the three tools I designed myself. A sales rep does not just record what happened. They commit to what is next. This tool books a follow-up date directly into the form."

[Type this in the chat input.]

    Schedule a follow-up next Tuesday at 2pm to discuss pricing.

[Press Enter and wait.]

Say:
"The Follow-up Actions field on the left has been filled with the scheduled date, time, and the reason. The AI parsed next Tuesday into an actual date, picked up the time, and added the note about pricing."

---

Step 8 — Tool 4: Suggest Follow-ups

Say:
"The fourth tool is suggest_follow_ups. It is different from schedule_follow_up. This one brainstorms a list of possible next actions based on the current interaction. It does not commit to one."

[Type this in the chat input.]

    Suggest follow-ups for this interaction.

[Press Enter and wait.]

Say:
"A new section has appeared near the bottom of the form, labeled AI Suggested Follow-ups. The agent looked at the current sentiment, the HCP name, and the topics discussed, and generated three tailored suggestions. These render as clickable links, which matches the screenshot in the assignment spec."

---

Step 9 — Tool 5: Save Interaction

Say:
"Finally, the fifth tool, save_interaction. This persists everything I just built into the database."

[Type this in the chat input.]

    Save this interaction.

[Press Enter and wait.]

Say:
"A green confirmation banner appears at the bottom of the form with the saved interaction ID. The AI's reply also confirms the save."

[Open a new browser tab and go to localhost:8000/docs.]

Say:
"Let me prove the save actually hit the database. This is the auto-generated Swagger UI for the FastAPI backend."

[Expand GET /interactions, click Try it out, then Execute.]

Say:
"Here is the row that was just saved. The HCP name is Dr. John, sentiment is Negative, the follow-up actions field has the scheduled date, and the materials shared list contains the brochure. Everything that the AI built on the form was correctly persisted."

---

Step 10 — Code Walkthrough: Backend

[Switch to VS Code. Open the backend folder.]

Say:
"Now let me walk through the code, starting with the backend."

[Open backend/app/agent/tools.py.]

Say:
"This file defines all five LangGraph tools. Each tool is a Python function decorated with the at-tool decorator from LangChain. The LLM uses the function signatures and the docstrings to figure out what arguments to pass and when to call which tool."

"Most tools return a patch dictionary, which the frontend merges into the Redux store. The save_interaction tool is special. It uses LangGraph's InjectedState pattern, which means the LLM sees it as a function with zero arguments. The tool reads the current form values directly from the agent's internal state. This is much more reliable than asking the LLM to re-send eleven fields when calling save."

[Open backend/app/agent/graph.py.]

Say:
"This is the LangGraph wiring. It is a simple StateGraph with three nodes. The agent node calls ChatGroq with the llama-3.1-8b-instant model, bound with all five tools. The tools node executes the tool the LLM selected. The collect node merges the tool result into the running form patch. The graph loops back to the agent until the LLM produces a text reply with no tool call, and then it exits."

"There is one important detail in the agent node. Once a tool has already run this turn, the agent re-invokes the LLM without tools bound. That forces it to produce a natural-language reply instead of chaining another tool call. This is the guardrail that enforces one tool per user message."

[Open backend/app/routers/chat.py.]

Say:
"This is the chat endpoint. It receives the chat history and the current form state from the frontend, trims the history to the last six messages to avoid context pollution, runs the graph with a retry-once safety net for transient Groq errors, and returns the assistant message, the merged form patch, and the list of tools that were called."

---

Step 11 — Code Walkthrough: Frontend

[Open frontend/src/store/interactionSlice.js.]

Say:
"This is the Redux slice for the form. The key reducer is applyPatch. It takes the patch object that came back from the backend and shallow-merges it into the form state. This is the only place where the form is allowed to be mutated."

[Open frontend/src/components/AIAssistantPanel.jsx.]

Say:
"This is the AI Assistant chat component. When the user sends a message, it posts to the slash chat endpoint along with the current form state. It then dispatches applyPatch with whatever form_patch came back. That is how the AI's tool calls flow into the visible form on the left."

[Open frontend/src/components/InteractionForm.jsx.]

Say:
"And this is the form component. Every input has readOnly or disabled set, so the user truly cannot type into it. The component is just a projection of the Redux state. There is no event handler that mutates the form from a click."

---

Step 12 — Wrap Up

[Switch back to the browser showing the running app.]

Say:
"To summarize, the assignment asked for a Log Interaction screen for an HCP CRM, where an AI agent is the only way to fill the form. I built it using React and Redux on the frontend, FastAPI and LangGraph on the backend, with Groq's llama-3.1-8b-instant as the LLM, since the original gemma2-9b-it model has been decommissioned by Groq."

"There are five LangGraph tools. The two mandatory ones, log_interaction and edit_interaction, plus three I designed: schedule_follow_up to book the next visit, suggest_follow_ups to brainstorm next actions, and save_interaction to persist to the database. The database is SQLite, seeded with four HCPs and four marketing materials, so the reviewer can run the project with zero setup."

"Thank you for watching."

---

Pre-Recording Checklist

(Run through these before hitting record so the take is smooth.)

- Groq API key is set in backend/.env
- Backend is NOT already running. You will start it on camera.
- Frontend is NOT already running. You will start it on camera.
- Delete or rename backend/hcp_crm.db before recording so the database starts fresh, otherwise the first saved interaction will be number 6 or higher instead of number 1.
- Browser zoom is at 100 percent.
- All system notifications are muted.
- VS Code is open at the project root with the README visible.
- The five test prompts are copied into a notes app, ready to paste, so you do not have to type them on camera.
- Run through the five prompts once silently the day before to confirm the Groq daily budget is not exhausted. Do not run the full demo more than once on recording day, since each test eats free-tier tokens.

---

Total Time Estimate

Step 1, intro: 45 seconds.
Steps 2 and 3, start servers: 90 seconds (includes uvicorn and Vite boot time).
Step 4, frontend tour: 60 seconds.
Step 5, log_interaction: 75 seconds (including AI thinking pause).
Step 6, edit_interaction: 60 seconds.
Step 7, schedule_follow_up: 60 seconds.
Step 8, suggest_follow_ups: 60 seconds.
Step 9, save_interaction plus Swagger proof: 90 seconds.
Step 10, backend code walkthrough: 2 minutes 30 seconds.
Step 11, frontend code walkthrough: 90 seconds.
Step 12, wrap up: 45 seconds.

Total: approximately 13 minutes.
