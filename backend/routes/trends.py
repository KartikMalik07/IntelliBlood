"""backend/routes/trends.py (auth-protected, uses user_id from JWT)"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from fastapi import APIRouter, Query, Depends
import database as db
from backend.auth import get_current_user

router = APIRouter()

DEFAULT_PARAMS = ["hemoglobin","wbc","platelets","glucose",
                  "cholesterol","creatinine","tsh","vitamin d"]


@router.get("/trends")
async def get_trends(
    params: str = Query(",".join(DEFAULT_PARAMS)),
    current_user: dict = Depends(get_current_user),
):
    param_names = [p.strip().lower() for p in params.split(",") if p.strip()] or DEFAULT_PARAMS
    return db.get_trends(current_user["id"], param_names)
