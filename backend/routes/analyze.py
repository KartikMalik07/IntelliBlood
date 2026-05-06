"""
backend/routes/analyze.py

POST /api/analyze
  Accepts a multipart form with:
    - file       : PDF or image (jpg/png)
    - file_type  : "pdf" | "image"
    - name, age, sex, symptoms, medications (all optional strings)

  Streams Server-Sent Events (SSE) with JSON payloads:
    { "type": "progress", "step": 1, "message": "..." }
    { "type": "progress", "step": 2, "message": "..." }
    { "type": "progress", "step": 3, "message": "..." }
    { "type": "done",     "report_id": 42, "data": { ...full result... } }
    { "type": "error",    "message": "..." }
"""

import sys
import os
import json
import base64
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from fastapi import APIRouter, UploadFile, File, Form
from fastapi.responses import StreamingResponse
from PIL import Image
import PyPDF2

from openai import OpenAI
from dotenv import load_dotenv

import database as db
from extractor import extract_parameters, compute_risk_score
from pdf_export import generate_pdf_report
from agents import run_analyst, run_researcher, run_advisor

load_dotenv()

router = APIRouter()

_api_key = os.getenv("OPENROUTER_API_KEY")
_client = OpenAI(
    base_url="https://openrouter.ai/api/v1", api_key=_api_key
) if _api_key else None


# ── Helpers ──────────────────────────────────────────────────────────────────

def _extract_pdf_text(path: str) -> str | None:
    try:
        with open(path, "rb") as f:
            reader = PyPDF2.PdfReader(f)
            text = ""
            for i, page in enumerate(reader.pages, 1):
                t = page.extract_text()
                if t:
                    text += f"\n--- Page {i} ---\n{t}"
        return text.strip() or None
    except Exception:
        return None


def _image_to_base64(path: str) -> str:
    img = Image.open(path).convert("RGB")
    from io import BytesIO
    buf = BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


def _build_patient_context(name, age, sex, symptoms, medications) -> str:
    parts = []
    if name:      parts.append(f"Name: {name}")
    if age:       parts.append(f"Age: {age}")
    if sex:       parts.append(f"Sex: {sex}")
    if symptoms:  parts.append(f"Current symptoms: {symptoms}")
    if medications: parts.append(f"Current medications: {medications}")
    return ", ".join(parts) if parts else "No patient context provided."


def _sse(payload: dict) -> str:
    return f"data: {json.dumps(payload)}\n\n"


# ── Route ─────────────────────────────────────────────────────────────────────

@router.post("/analyze")
async def analyze_report(
    file: UploadFile = File(...),
    file_type: str   = Form("pdf"),
    name:        str = Form(""),
    age:         str = Form(""),
    sex:         str = Form(""),
    symptoms:    str = Form(""),
    medications: str = Form(""),
):
    """
    Streams SSE events as the 3-agent pipeline executes.
    """
    if not _client:
        async def err():
            yield _sse({"type": "error", "message": "OPENROUTER_API_KEY not configured."})
        return StreamingResponse(err(), media_type="text/event-stream")

    file_bytes = await file.read()
    suffix = ".pdf" if file_type.lower() == "pdf" else ".png"

    async def stream():
        tmp_path = None
        try:
            # ── Save to temp file ─────────────────────────────────────────
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                tmp.write(file_bytes)
                tmp_path = tmp.name

            # ── Extract text ──────────────────────────────────────────────
            report_text = None
            if file_type.lower() == "pdf":
                report_text = _extract_pdf_text(tmp_path)
                if not report_text:
                    yield _sse({"type": "error",
                                "message": "Could not extract text from PDF. Try uploading as an image."})
                    return
            else:
                yield _sse({"type": "progress", "step": 0, "message": "Running vision model on image..."})
                b64 = _image_to_base64(tmp_path)
                resp = _client.chat.completions.create(
                    model="openai/gpt-4o-mini",
                    messages=[{"role": "user", "content": [
                        {"type": "text",
                         "text": "Extract all text from this blood test report image verbatim, preserving structure."},
                        {"type": "image_url",
                         "image_url": {"url": f"data:image/png;base64,{b64}"}},
                    ]}],
                )
                report_text = resp.choices[0].message.content

            patient_context = _build_patient_context(name, age, sex, symptoms, medications)

            # ── Agent 1 — Analyst ─────────────────────────────────────────
            yield _sse({"type": "progress", "step": 1,
                        "message": "🔬 Blood Test Analyst reviewing your report..."})
            analyst_output = run_analyst(report_text, patient_context)

            # ── Agent 2 — Researcher ──────────────────────────────────────
            yield _sse({"type": "progress", "step": 2,
                        "message": "📚 Medical Research Specialist finding context..."})
            researcher_output = run_researcher(analyst_output)

            # ── Agent 3 — Advisor ─────────────────────────────────────────
            yield _sse({"type": "progress", "step": 3,
                        "message": "💡 Health Advisor preparing recommendations..."})
            advisor_output = run_advisor(analyst_output, researcher_output, patient_context)

            # ── Structured extraction + risk score ────────────────────────
            yield _sse({"type": "progress", "step": 4,
                        "message": "⚙️ Extracting structured parameters..."})
            parameters = extract_parameters(
                analyst_output + "\n\n" + report_text[:3000], _client
            )
            risk = compute_risk_score(parameters)

            # ── Save to DB ────────────────────────────────────────────────
            age_int = int(age) if age and age.isdigit() else None
            report_id = db.save_report(
                patient_name   = name,
                patient_age    = age_int,
                patient_sex    = sex,
                symptoms       = symptoms,
                medications    = medications,
                raw_text       = report_text,
                analysis_text  = analyst_output,
                recommendations= advisor_output,
                risk_score     = risk["score"],
                risk_level     = risk["level"],
                parameters     = parameters,
            )

            # ── Done ──────────────────────────────────────────────────────
            yield _sse({
                "type": "done",
                "report_id": report_id,
                "data": {
                    "report_id":  report_id,
                    "patient_info": {
                        "name": name, "age": age_int, "sex": sex,
                        "symptoms": symptoms, "medications": medications,
                    },
                    "pipeline": {
                        "analyst":    analyst_output,
                        "researcher": researcher_output,
                        "advisor":    advisor_output,
                    },
                    "parameters": parameters,
                    "risk": risk,
                },
            })

        except Exception as e:
            yield _sse({"type": "error", "message": str(e)})
        finally:
            if tmp_path and os.path.exists(tmp_path):
                os.unlink(tmp_path)

    return StreamingResponse(stream(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache",
                                      "X-Accel-Buffering": "no"})
