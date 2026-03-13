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
