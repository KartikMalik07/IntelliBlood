"""
backend/routes/reports.py

GET    /api/reports           — list all reports (summary)
GET    /api/reports/{id}      — get single full report
DELETE /api/reports/{id}      — delete report
GET    /api/reports/{id}/pdf  — download PDF report
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

import database as db
from pdf_export import generate_pdf_report

router = APIRouter()


@router.get("/reports")
async def list_reports():
    return {"reports": db.get_all_reports()}


@router.get("/reports/{report_id}")
async def get_report(report_id: int):
    report = db.get_report_by_id(report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return report


@router.delete("/reports/{report_id}")
async def delete_report(report_id: int):
    report = db.get_report_by_id(report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    db.delete_report(report_id)
    return {"deleted": True}


@router.get("/reports/{report_id}/pdf")
async def download_pdf(report_id: int):
    report = db.get_report_by_id(report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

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

    from datetime import datetime
    filename = f"IntelliBlood_Report_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf"

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
