"""
backend/routes/analyze.py  (auth-protected version)
"""

import sys, os, json, base64, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from fastapi import APIRouter, UploadFile, File, Form, Depends
from fastapi.responses import StreamingResponse
from PIL import Image
import PyPDF2

from openai import OpenAI
from dotenv import load_dotenv

import database as db
from extractor import extract_parameters, compute_risk_score
from agents import run_analyst, run_researcher, run_advisor
from backend.auth import get_current_user

load_dotenv()
router   = APIRouter()
_api_key = os.getenv("OPENROUTER_API_KEY")
_client  = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=_api_key) if _api_key else None


def _extract_pdf_text(path):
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


def _image_to_base64(path):
    from io import BytesIO
    img = Image.open(path).convert("RGB")
    buf = BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


def _sse(payload): return f"data: {json.dumps(payload)}\n\n"


@router.post("/analyze")
async def analyze_report(
    file:        UploadFile = File(...),
    file_type:   str        = Form("pdf"),
    name:        str        = Form(""),
    age:         str        = Form(""),
    sex:         str        = Form(""),
    symptoms:    str        = Form(""),
    medications: str        = Form(""),
    current_user: dict      = Depends(get_current_user),
):
    if not _client:
        async def err():
            yield _sse({"type": "error", "message": "OPENROUTER_API_KEY not configured."})
        return StreamingResponse(err(), media_type="text/event-stream")

    file_bytes = await file.read()
    suffix     = ".pdf" if file_type.lower() == "pdf" else ".png"

    # Pre-fill from user profile if form fields empty
    eff_name = name.strip() or current_user.get("name", "")
    eff_age  = age.strip()  or (str(current_user["age"]) if current_user.get("age") else "")
    eff_sex  = sex.strip()  or current_user.get("sex", "")

    async def stream():
        tmp_path = None
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                tmp.write(file_bytes)
                tmp_path = tmp.name

            report_text = None
            if file_type.lower() == "pdf":
                report_text = _extract_pdf_text(tmp_path)
                if not report_text:
                    yield _sse({"type": "error", "message": "Could not extract text from PDF. Try uploading as an image."})
                    return
            else:
                yield _sse({"type": "progress", "step": 0, "message": "Running vision model on image..."})
                b64  = _image_to_base64(tmp_path)
                resp = _client.chat.completions.create(
                    model="openai/gpt-4o-mini",
                    messages=[{"role": "user", "content": [
                        {"type": "text", "text": "Extract all text from this blood test report image verbatim, preserving structure."},
                        {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
                    ]}],
                )
                report_text = resp.choices[0].message.content

            patient_ctx = ", ".join(filter(None, [
                f"Name: {eff_name}" if eff_name else None,
                f"Age: {eff_age}"   if eff_age  else None,
                f"Sex: {eff_sex}"   if eff_sex  else None,
                f"Symptoms: {symptoms}"     if symptoms    else None,
                f"Medications: {medications}" if medications else None,
            ])) or "No patient context provided."

            yield _sse({"type": "progress", "step": 1, "message": "🔬 Blood Test Analyst reviewing your report..."})
            analyst_output = run_analyst(report_text, patient_ctx)

            yield _sse({"type": "progress", "step": 2, "message": "📚 Research Specialist finding context..."})
            researcher_output = run_researcher(analyst_output)

            yield _sse({"type": "progress", "step": 3, "message": "💡 Health Advisor preparing recommendations..."})
            advisor_output = run_advisor(analyst_output, researcher_output, patient_ctx)

            yield _sse({"type": "progress", "step": 4, "message": "⚙️ Extracting structured parameters..."})
            parameters = extract_parameters(analyst_output + "\n\n" + report_text[:3000], _client)
            risk       = compute_risk_score(parameters)

            age_int   = int(eff_age) if eff_age and eff_age.isdigit() else None
            report_id = db.save_report(
                user_id         = current_user["id"],
                patient_name    = eff_name,
                patient_age     = age_int,
                patient_sex     = eff_sex,
                symptoms        = symptoms,
                medications     = medications,
                raw_text        = report_text,
                analysis_text   = analyst_output,
                recommendations = advisor_output,
                risk_score      = risk["score"],
                risk_level      = risk["level"],
                parameters      = parameters,
            )

            yield _sse({
                "type": "done",
                "report_id": report_id,
                "data": {
                    "report_id": report_id,
                    "patient_info": {"name": eff_name, "age": age_int, "sex": eff_sex,
                                     "symptoms": symptoms, "medications": medications},
                    "pipeline": {"analyst": analyst_output, "researcher": researcher_output, "advisor": advisor_output},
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
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
