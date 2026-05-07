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
from backend.routes import analyze, reports, chat, diet, trends

load_dotenv()

# ── App ──────────────────────────────────────────────────────────────────────
app = FastAPI(
    title="IntelliBlood API",
    description="AI-powered blood test analysis backend",
    version="1.0.0",
)

# ── CORS ─────────────────────────────────────────────────────────────────────
# Allow all origins — this API is public and uses no cookies/sessions.
# allow_credentials must be False when allow_origins=["*"] (Starlette rule).
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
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
app.include_router(chat.router,    prefix="/api")
app.include_router(diet.router,    prefix="/api")
app.include_router(trends.router,  prefix="/api")


@app.get("/api/health")
async def health():
    return {"status": "ok", "service": "IntelliBlood API"}
