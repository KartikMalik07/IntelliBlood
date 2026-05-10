"""
backend/main.py — IntelliBlood FastAPI Backend
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

import database as db
from backend.routes import analyze, reports, chat, diet, trends
from backend.routes import auth as auth_routes
from backend.routes import admin as admin_routes

load_dotenv()

app = FastAPI(
    title       = "IntelliBlood API",
    description = "AI-powered blood test analysis backend",
    version     = "2.0.0",
)

# ── CORS ──────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins     = ["*"],
    allow_credentials = False,
    allow_methods     = ["*"],
    allow_headers     = ["*"],
)

# ── DB init ───────────────────────────────────────────────────────────────────
@app.on_event("startup")
async def startup():
    db.init_db()

# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(auth_routes.router)          # /api/auth/*
app.include_router(admin_routes.router)         # /api/admin/*
app.include_router(analyze.router,  prefix="/api")
app.include_router(reports.router,  prefix="/api")
app.include_router(chat.router,     prefix="/api")
app.include_router(diet.router,     prefix="/api")
app.include_router(trends.router,   prefix="/api")


@app.get("/api/health")
async def health():
    return {"status": "ok", "service": "IntelliBlood API", "version": "2.0.0"}
