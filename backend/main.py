"""
backend/main.py — IntelliBlood FastAPI Backend
Exposes REST + SSE endpoints consumed by the React frontend.
"""

import sys
import os

# ── Make shared modules importable ──────────────────────────────────────────
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

import database as db
from backend.routes import analyze, reports, chat

load_dotenv()

# ── App ──────────────────────────────────────────────────────────────────────
app = FastAPI(
    title="IntelliBlood API",
    description="AI-powered blood test analysis backend",
    version="1.0.0",
)

# ── CORS ─────────────────────────────────────────────────────────────────────
# In production set ALLOWED_ORIGINS=https://your-app.vercel.app
# Multiple origins: comma-separated, e.g. "https://a.vercel.app,https://b.netlify.app"
_raw_origins = os.getenv("ALLOWED_ORIGINS", "")
_extra_origins = [o.strip() for o in _raw_origins.split(",") if o.strip()]
_origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:3000",
] + _extra_origins

app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── DB init on startup ───────────────────────────────────────────────────────
@app.on_event("startup")
async def startup():
    db.init_db()


# ── Routers ──────────────────────────────────────────────────────────────────
app.include_router(analyze.router, prefix="/api")
app.include_router(reports.router, prefix="/api")
app.include_router(chat.router, prefix="/api")


@app.get("/api/health")
async def health():
    return {"status": "ok", "service": "IntelliBlood API"}
