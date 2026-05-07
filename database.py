"""
database.py — SQLite persistence layer for IntelliBlood
Stores report sessions and extracted blood test parameters.
"""

import sqlite3
import json
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "db", "intelliblood.db")


def init_db():
    """Create tables if they don't exist."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            patient_name TEXT,
            patient_age INTEGER,
            patient_sex TEXT,
            symptoms TEXT,
            medications TEXT,
            raw_text TEXT,
            analysis_text TEXT,
            recommendations TEXT,
            risk_score REAL,
            risk_level TEXT,
            parameters_json TEXT
        )
    """)
    conn.commit()
    conn.close()


def save_report(
    patient_name: str,
    patient_age: int,
    patient_sex: str,
    symptoms: str,
    medications: str,
    raw_text: str,
    analysis_text: str,
    recommendations: str,
    risk_score: float,
    risk_level: str,
    parameters: list,
) -> int:
    """Save a report and return its ID."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        """
        INSERT INTO reports (
            created_at, patient_name, patient_age, patient_sex,
            symptoms, medications, raw_text, analysis_text,
            recommendations, risk_score, risk_level, parameters_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            patient_name,
            patient_age,
            patient_sex,
            symptoms,
            medications,
            raw_text,
            analysis_text,
            recommendations,
            risk_score,
            risk_level,
            json.dumps(parameters),
        ),
    )
    report_id = c.lastrowid
    conn.commit()
    conn.close()
    return report_id


def get_all_reports() -> list:
    """Return all reports ordered newest first (summary columns only)."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute(
        """
        SELECT id, created_at, patient_name, patient_age, patient_sex,
               risk_score, risk_level
        FROM reports
        ORDER BY id DESC
        """
    )
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return rows


def get_report_by_id(report_id: int) -> dict | None:
    """Return a single full report including parsed parameters list."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM reports WHERE id = ?", (report_id,))
    row = c.fetchone()
    conn.close()
    if not row:
        return None
    data = dict(row)
    data["parameters"] = json.loads(data.get("parameters_json") or "[]")
    return data


def delete_report(report_id: int):
    """Delete a report by ID."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("DELETE FROM reports WHERE id = ?", (report_id,))
    conn.commit()
    conn.close()


def get_unique_patients() -> list:
    """Return list of unique patient names that have reports."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        "SELECT DISTINCT patient_name FROM reports WHERE patient_name IS NOT NULL AND patient_name != '' ORDER BY patient_name"
    )
    names = [row[0] for row in c.fetchall()]
    conn.close()
    return names


def get_trends(patient_name: str, param_names: list) -> dict:
    """
    For a given patient, extract the requested parameters across all their reports
    ordered chronologically.

    Returns:
        {
          "dates": ["2024-01-01", ...],
          "report_ids": [1, 2, ...],
          "series": {
              "hemoglobin": [12.5, 13.1, None, ...],   # None if not found in that report
          }
        }
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute(
        """
        SELECT id, created_at, parameters_json
        FROM reports
        WHERE LOWER(patient_name) = LOWER(?)
        ORDER BY id ASC
        """,
        (patient_name,),
    )
    rows = c.fetchall()
    conn.close()

    dates      = []
    report_ids = []
    series     = {p: [] for p in param_names}

    for row in rows:
        dates.append(row["created_at"][:10])   # YYYY-MM-DD
        report_ids.append(row["id"])
        params = json.loads(row["parameters_json"] or "[]")
        # Build a quick lookup name→value_num for this report
        lookup = {}
        for p in params:
            n = (p.get("name") or "").lower().strip()
            lookup[n] = p.get("value_num")

        for pname in param_names:
            series[pname].append(lookup.get(pname.lower()))

    return {"dates": dates, "report_ids": report_ids, "series": series}

