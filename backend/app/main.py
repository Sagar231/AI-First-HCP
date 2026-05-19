"""FastAPI entry point."""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import FRONTEND_ORIGIN, GROQ_MODEL
from app.db.seed import seed
from app.routers import chat, interactions


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Create tables + seed reference data on first boot
    seed()
    yield


app = FastAPI(
    title="AI-First HCP CRM",
    description="Log Interaction Screen — LangGraph-driven backend",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_ORIGIN, "http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat.router, tags=["agent"])
app.include_router(interactions.router, tags=["crud"])


@app.get("/health")
def health():
    return {"status": "ok", "model": GROQ_MODEL}
