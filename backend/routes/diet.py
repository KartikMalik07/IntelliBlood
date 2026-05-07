"""
backend/routes/diet.py

POST /api/diet
  Body: { "report_id": 1, "diet_preference": "vegetarian", "fitness_goal": "weight_loss" }
  Returns structured meal plan based on blood test results.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

import database as db
from diet_engine import generate_plan

router = APIRouter()


class DietRequest(BaseModel):
    report_id:       int
    diet_preference: Optional[str] = "vegetarian"   # vegetarian | eggetarian | non-vegetarian
    fitness_goal:    Optional[str] = "maintenance"  # weight_loss | maintenance | weight_gain | muscle_building


@router.post("/diet")
async def get_diet_plan(request: DietRequest):
    report = db.get_report_by_id(request.report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    parameters = report.get("parameters", [])
    plan = generate_plan(
        parameters      = parameters,
        diet_preference = request.diet_preference or "vegetarian",
        fitness_goal    = request.fitness_goal    or "maintenance",
    )
    return plan
