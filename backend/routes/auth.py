"""
backend/routes/auth.py

POST /api/auth/register  — create a new user account
POST /api/auth/login     — authenticate and get JWT
GET  /api/auth/me        — get current user profile (requires token)
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, EmailStr
from typing import Optional

import database as db
from backend.auth import hash_password, verify_password, create_token, get_current_user
from fastapi import Depends

router = APIRouter(prefix="/api/auth", tags=["auth"])


# ── Schemas ───────────────────────────────────────────────────────────────────

class RegisterRequest(BaseModel):
    name:     str
    email:    str
    password: str
    age:      Optional[int]  = None
    sex:      Optional[str]  = None


class LoginRequest(BaseModel):
    email:    str
    password: str


def _user_public(user: dict) -> dict:
    """Strip password_hash before returning to client."""
    return {k: v for k, v in user.items() if k != "password_hash"}


# ── Routes ────────────────────────────────────────────────────────────────────

@router.post("/register")
async def register(req: RegisterRequest):
    if db.get_user_by_email(req.email):
        raise HTTPException(status_code=409, detail="Email already registered")

    uid = db.create_user(
        name          = req.name.strip(),
        email         = req.email.strip().lower(),
        password_hash = hash_password(req.password),
        role          = "user",
        age           = req.age,
        sex           = req.sex,
    )
    user  = db.get_user_by_id(uid)
    token = create_token(uid, user["role"])
    return {"token": token, "user": _user_public(user)}


@router.post("/login")
async def login(req: LoginRequest):
    user = db.get_user_by_email(req.email.strip().lower())
    if not user or not verify_password(req.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Incorrect email or password")

    token = create_token(user["id"], user["role"])
    return {"token": token, "user": _user_public(user)}


@router.get("/me")
async def me(current_user: dict = Depends(get_current_user)):
    return _user_public(current_user)
