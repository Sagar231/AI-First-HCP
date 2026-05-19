"""Centralized config loaded from environment variables."""
import os
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY: str | None = os.getenv("GROQ_API_KEY")
# NOTE: The assignment spec named `gemma2-9b-it`, but Groq retired that model on
# 2025-10-08 (see https://console.groq.com/docs/deprecations). Groq's documented
# replacement for it is `llama-3.1-8b-instant` — same parameter class, same "instant"
# tier — so we default to that. The spec's listed alternative `llama-3.3-70b-versatile`
# also works but burns through Groq's free-tier daily token cap quickly and emits
# malformed tool calls intermittently. Override either way via GROQ_MODEL in .env.
GROQ_MODEL: str = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")
DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./hcp_crm.db")
FRONTEND_ORIGIN: str = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")
