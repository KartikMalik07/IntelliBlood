"""
pdf_export.py — PDF report generator for IntelliBlood using fpdf2
"""

from fpdf import FPDF
from fpdf.enums import XPos, YPos
from datetime import datetime
import re


STATUS_COLORS = {
    "normal":     (34, 197, 94),    # green
    "borderline": (234, 179, 8),    # yellow
    "abnormal":   (239, 68, 68),    # red
    "unknown":    (156, 163, 175),  # gray
}


class IntelliBloodReport(FPDF):
    def __init__(self):
        super().__init__()
        self.set_auto_page_break(auto=True, margin=20)

    def header(self):
        self.set_fill_color(15, 23, 42)        # dark navy
        self.rect(0, 0, 210, 28, "F")
        self.set_font("Helvetica", "B", 18)
        self.set_text_color(99, 179, 237)       # blue accent
        self.set_y(8)
        self.cell(0, 8, "IntelliBlood", align="L",
                  new_x=XPos.RIGHT, new_y=YPos.TOP)
        self.set_font("Helvetica", "", 9)
        self.set_text_color(148, 163, 184)
        self.cell(0, 8, "AI-Powered Blood Test Analysis", align="R",
                  new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_font("Helvetica", "", 8)
        self.cell(
            0, 6,
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')} | For educational use only",
            align="L", new_x=XPos.LMARGIN, new_y=YPos.NEXT,
        )
        self.set_text_color(0, 0, 0)
        self.ln(6)

    def footer(self):
        self.set_y(-14)
        self.set_font("Helvetica", "I", 7)
        self.set_text_color(150, 150, 150)
        self.cell(
            0, 6,
            "[!] DISCLAIMER: This report is for EDUCATIONAL PURPOSES ONLY and does NOT constitute medical advice. "
            "Always consult a qualified healthcare professional.",
            align="C",
        )

    def section_title(self, title: str):
        self.set_fill_color(15, 23, 42)
        self.set_text_color(99, 179, 237)
        self.set_font("Helvetica", "B", 11)
        self.cell(0, 8, f"  {title}", new_x=XPos.LMARGIN, new_y=YPos.NEXT, fill=True)
        self.set_text_color(0, 0, 0)
        self.ln(2)


def _strip_md(text: str) -> str:
    """Remove markdown formatting for plain-text PDF output."""
    text = re.sub(r"\*{1,3}(.+?)\*{1,3}", r"\1", text)
    text = re.sub(r"#{1,6}\s*", "", text)
    text = re.sub(r"`(.+?)`", r"\1", text)
    return text.strip()


def _to_latin1(text: str) -> str:
    """
    Sanitize text for use with fpdf2's built-in Helvetica font (latin-1 only).
    Replaces common Unicode characters with ASCII equivalents and drops any
    remaining characters that can't be encoded in latin-1.
    """
    replacements = {
        "\u2013": "-",   # en-dash
        "\u2014": "--",  # em-dash
        "\u2022": "*",   # bullet
        "\u2019": "'",   # right single quote
        "\u2018": "'",   # left single quote
        "\u201c": '"',   # left double quote
        "\u201d": '"',   # right double quote
        "\u2026": "...", # ellipsis
        "\u2192": "->",  # right arrow
        "\u2190": "<-",  # left arrow
        "\u00b7": "*",   # middle dot
        "\u25cf": "*",   # black circle
        "\u2713": "OK",  # check mark
        "\u2714": "OK",  # heavy check mark
        "\u2715": "X",   # multiplication X
        "\u2716": "X",   # heavy X
        "\u26a0": "[!]", # warning sign
        "\u2764": "<3",  # heart
    }
    for char, replacement in replacements.items():
        text = text.replace(char, replacement)
    # Drop any remaining chars outside latin-1
    return text.encode("latin-1", errors="ignore").decode("latin-1")


def generate_pdf_report(
    patient_name: str,
    patient_age: int,
    patient_sex: str,
    symptoms: str,
    medications: str,
    parameters: list[dict],
    analysis_text: str,
    recommendations: str,
    risk_score: float,
    risk_level: str,
) -> bytes:
    """Generate and return a PDF report as bytes."""

    pdf = IntelliBloodReport()
    pdf.add_page()

    # --- Patient Info ---
    pdf.section_title("Patient Information")
    pdf.set_font("Helvetica", "", 10)
    info_pairs = [
        ("Name", patient_name or "N/A"),
        ("Age", str(patient_age) if patient_age else "N/A"),
        ("Sex", patient_sex or "N/A"),
        ("Symptoms", symptoms or "None reported"),
        ("Medications", medications or "None reported"),
    ]
    for label, value in info_pairs:
        pdf.set_x(pdf.l_margin)  # ensure x is at left margin each iteration
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(38, 6, f"{label}:", new_x=XPos.RIGHT, new_y=YPos.TOP)
        pdf.set_font("Helvetica", "", 10)
        # multi_cell width = page width minus label width minus margins
        pdf.multi_cell(pdf.epw - 38, 6, _to_latin1(value))
    pdf.ln(4)

    # --- Health Score ---
    pdf.section_title("Overall Health Score")
    score_color = (
        (34, 197, 94) if risk_score >= 70
        else (234, 179, 8) if risk_score >= 40
        else (239, 68, 68)
    )
    pdf.set_font("Helvetica", "B", 36)
    pdf.set_text_color(*score_color)
    pdf.cell(0, 16, f"{int(risk_score)}/100", align="C",
             new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 8, risk_level, align="C",
             new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_text_color(0, 0, 0)
    pdf.ln(4)

    # --- Parameter Table ---
    if parameters:
        pdf.section_title("Blood Test Parameters")
        # Header
        pdf.set_fill_color(30, 41, 59)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("Helvetica", "B", 9)
        col_w = [62, 28, 24, 50, 28]
        headers = ["Parameter", "Value", "Unit", "Reference Range", "Status"]
        for w, h in zip(col_w, headers):
            pdf.cell(w, 7, h, border=0, fill=True, align="C",
                     new_x=XPos.RIGHT, new_y=YPos.TOP)
        pdf.ln()
        pdf.set_text_color(0, 0, 0)
        pdf.set_font("Helvetica", "", 9)

        for i, p in enumerate(parameters):
            fill = i % 2 == 0
            pdf.set_fill_color(241, 245, 249) if fill else pdf.set_fill_color(255, 255, 255)
            status = p.get("status", "unknown").lower()
            r, g, b = STATUS_COLORS.get(status, (156, 163, 175))
            cells = [
                p.get("name", ""),
                str(p.get("value", "")),
                p.get("unit", ""),
                p.get("reference_range", ""),
                status.capitalize(),
            ]
            for j, (w, val) in enumerate(zip(col_w, cells)):
                if j == 4:
                    pdf.set_text_color(r, g, b)
                    pdf.set_font("Helvetica", "B", 9)
                cell_text = _to_latin1(str(val))[:30]
                pdf.cell(w, 6, cell_text, border=0, fill=fill, align="C",
                         new_x=XPos.RIGHT, new_y=YPos.TOP)
                if j == 4:
                    pdf.set_text_color(0, 0, 0)
                    pdf.set_font("Helvetica", "", 9)
            pdf.ln()
        pdf.ln(4)

    # --- Analysis ---
    pdf.section_title("AI Analysis")
    pdf.set_font("Helvetica", "", 9)
    cleaned = _to_latin1(_strip_md(analysis_text or "No analysis available."))
    pdf.multi_cell(0, 5, cleaned[:3000])
    pdf.ln(4)

    # --- Recommendations ---
    if recommendations:
        pdf.section_title("Health Recommendations")
        pdf.set_font("Helvetica", "", 9)
        cleaned_rec = _to_latin1(_strip_md(recommendations))
        pdf.multi_cell(0, 5, cleaned_rec[:2000])

    return bytes(pdf.output())
