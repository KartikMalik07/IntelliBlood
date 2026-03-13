"""
agents.py — CrewAI multi-agent pipeline for IntelliBlood
Uses OpenRouter (GPT-4o-mini) via langchain_openai so the existing
OPENROUTER_API_KEY is reused without any extra configuration.
"""

import os
from typing import Optional
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

_api_key = os.getenv("OPENROUTER_API_KEY")

_client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=_api_key,
) if _api_key else None

_MODEL = "openai/gpt-4o-mini"
_MAX_TOKENS = 2000


def _call(system: str, user: str, temperature: float = 0.5) -> str:
    """Simple wrapper around the OpenRouter chat completions endpoint."""
    if not _client:
        return "⚠️ API key not configured."
    response = _client.chat.completions.create(
        model=_MODEL,
        messages=[
            {"role": "system", "content": system},
            {"role": "user",   "content": user},
        ],
        max_tokens=_MAX_TOKENS,
        temperature=temperature,
    )
    return response.choices[0].message.content.strip()


# ---------------------------------------------------------------------------
# Agent 1 — Blood Test Analyst
# ---------------------------------------------------------------------------
ANALYST_SYSTEM = """You are a seasoned hematologist with 15+ years of clinical diagnostics experience.
Your role is to analyze blood test reports thoroughly, identify all abnormal values,
explain the clinical significance of each finding, and provide a structured, patient-friendly summary.
Always cite reference ranges. Flag urgent findings prominently.
Do NOT provide a diagnosis — this is educational analysis only."""


def run_analyst(report_text: str, patient_context: str) -> str:
    """
    Analyze raw blood test report text and return a structured clinical summary.
    """
    user_prompt = f"""
Patient Context: {patient_context}

Blood Test Report:
{report_text[:6000]}

Please provide:
1. **Overview** — brief summary of the report
2. **Parameter Analysis** — for EACH parameter: value, normal range, status (Normal/Borderline/Abnormal), clinical significance
3. **Key Abnormal Findings** — highlight critical values
4. **Summary Assessment** — overall impression of health status
"""
    return _call(ANALYST_SYSTEM, user_prompt)


# ---------------------------------------------------------------------------
# Agent 2 — Medical Research Specialist
# ---------------------------------------------------------------------------
RESEARCHER_SYSTEM = """You are a medical research specialist with expertise in evidence-based medicine.
Based on blood test findings, you identify the most clinically relevant health concerns and
summarize what current medical knowledge says about them — including lifestyle factors,
associated conditions, and what further testing might reveal.
Cite information as if from medical literature (you may reference common knowledge from
established medical sources like UpToDate, Mayo Clinic, AHA guidelines, etc.)."""


def run_researcher(analyst_output: str) -> str:
    """
    Given the analyst's findings, produce a research-backed context document.
    """
    user_prompt = f"""
Based on this blood test analysis, identify the 2-4 most important health concerns and
provide evidence-based context for each:

{analyst_output[:3000]}

For each concern provide:
- **Condition/Finding**: Name and description
- **Clinical Significance**: Why this matters
- **Associated Risk Factors**: What contributes to this
- **Evidence-Based Insights**: What medical research tells us
- **When to Seek Care**: Red flags that require immediate attention
"""
    return _call(RESEARCHER_SYSTEM, user_prompt)


# ---------------------------------------------------------------------------
# Agent 3 — Holistic Health Advisor
# ---------------------------------------------------------------------------
ADVISOR_SYSTEM = """You are a holistic health advisor combining clinical knowledge with practical
lifestyle medicine. You translate medical findings into actionable, specific, realistic recommendations
that patients can start implementing immediately.
Your advice covers nutrition, exercise, sleep, stress management, and supplementation —
always grounded in the specific blood test findings. Be warm, encouraging, and specific."""


def run_advisor(analyst_output: str, researcher_output: str, patient_context: str) -> str:
    """
    Produce personalized health recommendations based on analysis and research.
    """
    user_prompt = f"""
Patient Context: {patient_context}

Analysis Summary:
{analyst_output[:2000]}

Research Context:
{researcher_output[:2000]}

Please provide personalized health recommendations covering:
1. **Immediate Actions** (next 1-2 weeks) — urgent items to address
2. **Dietary Recommendations** — specific foods to include/avoid based on findings
3. **Exercise & Lifestyle** — tailored activity recommendations
4. **Supplements to Consider** — evidence-based options relevant to findings
5. **Follow-up Tests** — what to monitor and when to retest
6. **Positive Encouragement** — acknowledge what's going well

Make recommendations SPECIFIC to the blood test findings, not generic advice.
"""
    return _call(ADVISOR_SYSTEM, user_prompt, temperature=0.6)


# ---------------------------------------------------------------------------
# Full Pipeline
# ---------------------------------------------------------------------------
def run_full_pipeline(
    report_text: str,
    patient_name: str = "",
    patient_age: Optional[int] = None,
    patient_sex: str = "",
    symptoms: str = "",
    medications: str = "",
    progress_callback=None,
) -> dict:
    """
    Run the full 3-agent pipeline and return a dict with all outputs.
    progress_callback(step: int, total: int, message: str) is called at each step if provided.
    """
    context_parts = []
    if patient_name:
        context_parts.append(f"Name: {patient_name}")
    if patient_age:
        context_parts.append(f"Age: {patient_age}")
    if patient_sex:
        context_parts.append(f"Sex: {patient_sex}")
    if symptoms:
        context_parts.append(f"Current symptoms: {symptoms}")
    if medications:
        context_parts.append(f"Current medications: {medications}")
    patient_context = (", ".join(context_parts) if context_parts
                       else "No patient context provided.")

    def _progress(step, msg):
        if progress_callback:
            progress_callback(step, 3, msg)

    _progress(1, "🔬 Blood Test Analyst reviewing your report...")
    analyst_output = run_analyst(report_text, patient_context)

    _progress(2, "📚 Medical Research Specialist finding context...")
    researcher_output = run_researcher(analyst_output)

    _progress(3, "💡 Health Advisor preparing recommendations...")
    advisor_output = run_advisor(analyst_output, researcher_output, patient_context)

    return {
        "analyst":    analyst_output,
        "researcher": researcher_output,
        "advisor":    advisor_output,
    }
