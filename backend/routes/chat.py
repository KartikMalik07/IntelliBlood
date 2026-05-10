"""backend/routes/chat.py (auth-protected)"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import List, Optional
from openai import OpenAI
from dotenv import load_dotenv

import database as db
from backend.auth import get_current_user

load_dotenv()
router   = APIRouter()
_api_key = os.getenv("OPENROUTER_API_KEY")
_client  = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=_api_key) if _api_key else None


class ChatMessage(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    report_id: int
    message: str
    history: Optional[List[ChatMessage]] = []


@router.post("/chat")
async def chat(req: ChatRequest, current_user: dict = Depends(get_current_user)):
    if not _client:
        raise HTTPException(status_code=500, detail="OPENROUTER_API_KEY not configured.")

    report = db.get_report_by_id(req.report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    if current_user["role"] != "admin" and report.get("user_id") != current_user["id"]:
        raise HTTPException(status_code=403, detail="Access denied")

    pi_name = report.get("patient_name") or current_user.get("name", "Unknown")
    pi_age  = report.get("patient_age")  or current_user.get("age", "N/A")
    pi_sex  = report.get("patient_sex")  or current_user.get("sex", "N/A")
    analysis = report.get("analysis_text", "")[:3000]
    score, level = report.get("risk_score", 0), report.get("risk_level", "")

    system_prompt = (
        "You are IntelliBlood's medical AI assistant. Answer questions specifically "
        "about the user's blood test findings below. Be clear, accurate, empathetic, "
        "and always remind the user to consult a healthcare professional.\n\n"
        f"PATIENT: {pi_name}, Age: {pi_age}, Sex: {pi_sex}\n\n"
        f"ANALYSIS SUMMARY:\n{analysis}\n\n"
        f"HEALTH SCORE: {score}/100 ({level})"
    )

    messages = [{"role": "system", "content": system_prompt}]
    for h in (req.history or []):
        messages.append({"role": h.role, "content": h.content})
    messages.append({"role": "user", "content": req.message})

    try:
        resp  = _client.chat.completions.create(model="openai/gpt-4o-mini", messages=messages,
                                                max_tokens=600, temperature=0.5)
        reply = resp.choices[0].message.content.strip()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    return {"reply": reply}
