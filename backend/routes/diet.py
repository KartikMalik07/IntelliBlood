"""backend/routes/diet.py (auth-protected)"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional

import database as db
from diet_engine import generate_plan
from backend.auth import get_current_user

router = APIRouter()


class DietRequest(BaseModel):
    report_id:       int
    diet_preference: Optional[str] = "vegetarian"
    fitness_goal:    Optional[str] = "maintenance"


@router.post("/diet")
async def get_diet_plan(req: DietRequest, current_user: dict = Depends(get_current_user)):
    report = db.get_report_by_id(req.report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    if current_user["role"] != "admin" and report.get("user_id") != current_user["id"]:
        raise HTTPException(status_code=403, detail="Access denied")

    plan = generate_plan(
        parameters      = report.get("parameters", []),
        diet_preference = req.diet_preference or "vegetarian",
        fitness_goal    = req.fitness_goal    or "maintenance",
    )
    return plan
