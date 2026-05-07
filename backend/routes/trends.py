"""
backend/routes/trends.py

GET /api/trends/patients              — list unique patient names
GET /api/trends?patient=X&params=a,b  — time-series data for given patient + params
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from fastapi import APIRouter, Query
from typing import List

import database as db

router = APIRouter()

# Sensible default parameters to trend
DEFAULT_PARAMS = [
    "hemoglobin", "wbc", "platelets", "glucose",
    "cholesterol", "creatinine", "tsh", "vitamin d",
]


@router.get("/trends/patients")
async def list_patients():
    """Return unique patient names that have stored reports."""
    return {"patients": db.get_unique_patients()}


@router.get("/trends")
async def get_trends(
    patient: str = Query(..., description="Patient name (case-insensitive)"),
    params:  str = Query(
        ",".join(DEFAULT_PARAMS),
        description="Comma-separated parameter names to trend",
    ),
):
    """
    Return time-series values for the requested parameters across all
    reports belonging to the given patient, ordered chronologically.
    """
    param_names = [p.strip().lower() for p in params.split(",") if p.strip()]
    if not param_names:
        param_names = DEFAULT_PARAMS

    data = db.get_trends(patient, param_names)
    return data
