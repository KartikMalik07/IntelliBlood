"""
extractor.py — Structured parameter extraction and risk scoring for IntelliBlood
"""

import json
import re

# ---------------------------------------------------------------------------
# Fallback reference ranges for 30+ common blood markers.
# Format: {name: (low, high, unit)}
# ---------------------------------------------------------------------------
REFERENCE_RANGES = {
    # Complete Blood Count
    "hemoglobin":       (12.0, 17.5, "g/dL"),
    "hgb":              (12.0, 17.5, "g/dL"),
    "hematocrit":       (36.0, 52.0, "%"),
    "hct":              (36.0, 52.0, "%"),
    "rbc":              (4.0,  5.9,  "million/µL"),
    "wbc":              (4.5,  11.0, "K/µL"),
    "platelets":        (150,  400,  "K/µL"),
    "plt":              (150,  400,  "K/µL"),
    "mcv":              (80,   100,  "fL"),
    "mch":              (27,   33,   "pg"),
    "mchc":             (32,   36,   "g/dL"),
    "rdw":              (11.5, 14.5, "%"),
    "neutrophils":      (40,   70,   "%"),
    "lymphocytes":      (20,   45,   "%"),
    "monocytes":        (2,    10,   "%"),
    "eosinophils":      (1,    6,    "%"),
    "basophils":        (0,    2,    "%"),
    # Metabolic Panel
    "glucose":          (70,   100,  "mg/dL"),
    "hba1c":            (4.0,  5.7,  "%"),
    "creatinine":       (0.6,  1.2,  "mg/dL"),
    "bun":              (7,    20,   "mg/dL"),
    "sodium":           (136,  145,  "mEq/L"),
    "potassium":        (3.5,  5.0,  "mEq/L"),
    "chloride":         (98,   107,  "mEq/L"),
    "bicarbonate":      (22,   29,   "mEq/L"),
    "calcium":          (8.5,  10.5, "mg/dL"),
    "uric acid":        (3.5,  7.2,  "mg/dL"),
    # Liver Function
    "alt":              (7,    56,   "U/L"),
    "ast":              (10,   40,   "U/L"),
    "alp":              (44,   147,  "U/L"),
    "bilirubin":        (0.1,  1.2,  "mg/dL"),
    "albumin":          (3.5,  5.0,  "g/dL"),
    # Lipid Panel
    "cholesterol":      (0,    200,  "mg/dL"),
    "total cholesterol":(0,    200,  "mg/dL"),
    "ldl":              (0,    100,  "mg/dL"),
    "hdl":              (40,   999,  "mg/dL"),
    "triglycerides":    (0,    150,  "mg/dL"),
    # Thyroid
    "tsh":              (0.4,  4.0,  "mIU/L"),
    "t3":               (80,   200,  "ng/dL"),
    "t4":               (5.0,  12.0, "µg/dL"),
    "free t4":          (0.8,  1.8,  "ng/dL"),
    # Inflammation
    "crp":              (0,    10,   "mg/L"),
    "esr":              (0,    20,   "mm/hr"),
    # Iron
    "iron":             (60,   170,  "µg/dL"),
    "ferritin":         (12,   300,  "ng/mL"),
    "tibc":             (250,  370,  "µg/dL"),
    # Vitamins
    "vitamin d":        (30,   100,  "ng/mL"),
    "vitamin b12":      (200,  900,  "pg/mL"),
    "folate":           (5,    999,  "ng/mL"),
}

# Map parameter categories to body systems for risk breakdown
SYSTEM_MAP = {
    "hematology":   ["hemoglobin", "hgb", "hematocrit", "hct", "rbc", "wbc",
                     "platelets", "plt", "mcv", "mch", "mchc", "rdw",
                     "neutrophils", "lymphocytes", "monocytes", "eosinophils", "basophils"],
    "metabolic":    ["glucose", "hba1c", "creatinine", "bun", "sodium",
                     "potassium", "chloride", "bicarbonate", "calcium", "uric acid"],
    "liver":        ["alt", "ast", "alp", "bilirubin", "albumin"],
    "lipid":        ["cholesterol", "total cholesterol", "ldl", "hdl", "triglycerides"],
    "thyroid":      ["tsh", "t3", "t4", "free t4"],
    "inflammation": ["crp", "esr"],
    "iron":         ["iron", "ferritin", "tibc"],
    "vitamins":     ["vitamin d", "vitamin b12", "folate"],
}


def _parse_value(val_str: str) -> float | None:
    """Extract first numeric value from a string."""
    try:
        m = re.search(r"[-+]?\d*\.?\d+", str(val_str))
        return float(m.group()) if m else None
    except Exception:
        return None


def _parse_reference_range(ref_str: str) -> tuple[float | None, float | None]:
    """Parse strings like '4.5 - 11.0' or '<200' or '>40'."""
    ref_str = str(ref_str).strip()
    # Range: "4.5 - 11.0" or "4.5–11.0"
    m = re.search(r"([\d.]+)\s*[-–]\s*([\d.]+)", ref_str)
    if m:
        return float(m.group(1)), float(m.group(2))
    # Upper bound: <200
    m = re.search(r"<\s*([\d.]+)", ref_str)
    if m:
        return 0.0, float(m.group(1))
    # Lower bound: >40
    m = re.search(r">\s*([\d.]+)", ref_str)
    if m:
        return float(m.group(1)), float("inf")
    return None, None


def _classify_status(value: float, low: float | None, high: float | None, name: str) -> str:
    """Determine normal / borderline / abnormal."""
    if low is None or high is None:
        return "unknown"
    borderline_pct = 0.10  # within 10% of boundary → borderline
    range_span = (high - low) if high != float("inf") else low
    margin = range_span * borderline_pct if range_span > 0 else 0
    if value < low:
        return "borderline" if value >= low - margin else "abnormal"
    if high != float("inf") and value > high:
        return "borderline" if value <= high + margin else "abnormal"
    return "normal"


def enrich_parameter(param: dict) -> dict:
    """
    Given a raw parameter dict {name, value, unit, reference_range, status},
    try to fill in missing reference_range / status using REFERENCE_RANGES fallback.
    Returns enriched dict.
    """
    name_key = param.get("name", "").lower().strip()
    val_num = _parse_value(param.get("value"))
    low_r, high_r = _parse_reference_range(param.get("reference_range", ""))

    # Try fallback reference ranges
    if (low_r is None or high_r is None):
        for key in REFERENCE_RANGES:
            if key in name_key or name_key in key:
                fb_low, fb_high, fb_unit = REFERENCE_RANGES[key]
                low_r, high_r = fb_low, fb_high
                if not param.get("unit"):
                    param["unit"] = fb_unit
                if not param.get("reference_range"):
                    param["reference_range"] = f"{fb_low} – {fb_high} {fb_unit}"
                break

    # Override status based on numeric comparison
    if val_num is not None and low_r is not None and high_r is not None:
        param["status"] = _classify_status(val_num, low_r, high_r, name_key)
        param["value_num"] = val_num
        param["ref_low"] = low_r
        param["ref_high"] = high_r if high_r != float("inf") else None
    else:
        param.setdefault("status", "unknown")
        param["value_num"] = val_num

    return param


def extract_parameters(analysis_text: str, client) -> list[dict]:
    """
    Ask the AI to extract structured blood parameters from the analysis text.
    Returns a list of enriched parameter dicts.
    """
    extraction_prompt = """From the medical blood test analysis below, extract every blood test parameter and return ONLY a JSON array.

Each item must have these exact keys:
- "name": parameter name (string)
- "value": reported value as string (e.g. "13.5")
- "unit": unit of measurement (e.g. "g/dL")
- "reference_range": normal range as string (e.g. "12.0 – 17.5") or "" if not stated
- "status": one of "normal", "borderline", "abnormal", or "unknown"

Return ONLY the JSON array, no other text, no markdown fences.

Analysis text:
""" + analysis_text[:6000]

    try:
        response = client.chat.completions.create(
            model="openai/gpt-4o-mini",
            messages=[{"role": "user", "content": extraction_prompt}],
            temperature=0,
        )
        raw = response.choices[0].message.content.strip()
        # Strip markdown code fences if present
        raw = re.sub(r"^```[a-z]*\n?", "", raw)
        raw = re.sub(r"\n?```$", "", raw)
        params = json.loads(raw)
        if not isinstance(params, list):
            params = []
    except Exception:
        params = []

    # Enrich each parameter
    return [enrich_parameter(p) for p in params]


def compute_risk_score(parameters: list[dict]) -> dict:
    """
    Compute an overall health risk score (0–100, lower is better)
    and per-system breakdowns.
    """
    if not parameters:
        return {"score": 0, "level": "Unknown", "systems": {}}

    # Weight: abnormal=3, borderline=1, unknown=0.5, normal=0
    weights = {"abnormal": 3, "borderline": 1, "unknown": 0.5, "normal": 0}
    total_weight = 0
    max_weight = len(parameters) * 3  # if all were abnormal

    system_issues: dict[str, dict] = {}

    for p in parameters:
        status = p.get("status", "unknown").lower()
        total_weight += weights.get(status, 0)

        name_lower = p.get("name", "").lower()
        for system, markers in SYSTEM_MAP.items():
            if any(m in name_lower or name_lower in m for m in markers):
                if system not in system_issues:
                    system_issues[system] = {"abnormal": 0, "borderline": 0, "total": 0}
                system_issues[system]["total"] += 1
                if status == "abnormal":
                    system_issues[system]["abnormal"] += 1
                elif status == "borderline":
                    system_issues[system]["borderline"] += 1

    score = round((total_weight / max_weight) * 100) if max_weight > 0 else 0
    # Invert: 100 = perfect health, 0 = everything abnormal
    health_score = max(0, 100 - score)

    if health_score >= 85:
        level = "Excellent"
    elif health_score >= 70:
        level = "Good"
    elif health_score >= 55:
        level = "Fair"
    elif health_score >= 40:
        level = "Poor"
    else:
        level = "Critical"

    return {"score": health_score, "level": level, "systems": system_issues}
