"""
backend/routes/reports.py  (auth-protected version)
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import Response
from datetime import datetime

import database as db
from pdf_export import generate_pdf_report
from backend.auth import get_current_user

router = APIRouter()


def _check_owner(report: dict, current_user: dict):
    """Raise 403 if the report doesn't belong to this user (admin bypasses)."""
    if current_user["role"] == "admin":
        return
    if report.get("user_id") != current_user["id"]:
        raise HTTPException(status_code=403, detail="Access denied")


@router.get("/reports")
async def list_reports(current_user: dict = Depends(get_current_user)):
    uid = None if current_user["role"] == "admin" else current_user["id"]
    return {"reports": db.get_all_reports(user_id=uid)}


@router.get("/reports/{report_id}")
async def get_report(report_id: int, current_user: dict = Depends(get_current_user)):
    report = db.get_report_by_id(report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    _check_owner(report, current_user)
    return report


@router.delete("/reports/{report_id}")
async def delete_report(report_id: int, current_user: dict = Depends(get_current_user)):
    report = db.get_report_by_id(report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    _check_owner(report, current_user)
    db.delete_report(report_id)
    return {"deleted": True}


@router.get("/reports/{report_id}/pdf")
async def download_pdf(report_id: int, current_user: dict = Depends(get_current_user)):
    report = db.get_report_by_id(report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    _check_owner(report, current_user)

    pdf_bytes = generate_pdf_report(
        patient_name    = report.get("patient_name", ""),
        patient_age     = report.get("patient_age"),
        patient_sex     = report.get("patient_sex", ""),
        symptoms        = report.get("symptoms", ""),
        medications     = report.get("medications", ""),
        parameters      = report.get("parameters", []),
        analysis_text   = report.get("analysis_text", ""),
        recommendations = report.get("recommendations", ""),
        risk_score      = report.get("risk_score", 0),
        risk_level      = report.get("risk_level", ""),
    )
    filename = f"IntelliBlood_Report_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf"
    return Response(
        content     = pdf_bytes,
        media_type  = "application/pdf",
        headers     = {"Content-Disposition": f'attachment; filename="{filename}"'},
    )
