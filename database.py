"""
database.py — SQLite persistence layer for IntelliBlood
Stores users, report sessions, and extracted blood test parameters.
"""

import sqlite3
import json
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "db", "intelliblood.db")


def _connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create tables if they don't exist; migrate existing tables safely."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = _connect()
    c = conn.cursor()

    # ── Users table ─────────────────────────────────────────────────────────
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            name          TEXT NOT NULL,
            email         TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            role          TEXT NOT NULL DEFAULT 'user',
            age           INTEGER,
            sex           TEXT,
            created_at    TEXT NOT NULL
        )
    """)

    # ── Reports table ────────────────────────────────────────────────────────
    c.execute("""
        CREATE TABLE IF NOT EXISTS reports (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at      TEXT NOT NULL,
            user_id         INTEGER REFERENCES users(id),
            patient_name    TEXT,
            patient_age     INTEGER,
            patient_sex     TEXT,
            symptoms        TEXT,
            medications     TEXT,
            raw_text        TEXT,
            analysis_text   TEXT,
            recommendations TEXT,
            risk_score      REAL,
            risk_level      TEXT,
            parameters_json TEXT
        )
    """)

    # ── Safe migration: add user_id to existing reports table ────────────────
    try:
        c.execute("ALTER TABLE reports ADD COLUMN user_id INTEGER REFERENCES users(id)")
    except sqlite3.OperationalError:
        pass  # column already exists

    conn.commit()
    conn.close()


# ── User CRUD ────────────────────────────────────────────────────────────────

def create_user(name: str, email: str, password_hash: str,
                role: str = "user", age: int = None, sex: str = None) -> int:
    conn = _connect()
    c = conn.cursor()
    c.execute(
        """
        INSERT INTO users (name, email, password_hash, role, age, sex, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (name, email, password_hash, role, age, sex,
         datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
    )
    uid = c.lastrowid
    conn.commit()
    conn.close()
    return uid


def get_user_by_email(email: str) -> dict | None:
    conn = _connect()
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE LOWER(email) = LOWER(?)", (email,))
    row = c.fetchone()
    conn.close()
    return dict(row) if row else None


def get_user_by_id(user_id: int) -> dict | None:
    conn = _connect()
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    row = c.fetchone()
    conn.close()
    return dict(row) if row else None


def get_all_users() -> list:
    """Return all users with their report counts (admin view)."""
    conn = _connect()
    c = conn.cursor()
    c.execute("""
        SELECT u.id, u.name, u.email, u.role, u.age, u.sex, u.created_at,
               COUNT(r.id) AS report_count
        FROM users u
        LEFT JOIN reports r ON r.user_id = u.id
        GROUP BY u.id
        ORDER BY u.created_at DESC
    """)
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return rows


def delete_user(user_id: int):
    """Delete user; keep their reports but nullify user_id FK."""
    conn = _connect()
    c = conn.cursor()
    c.execute("UPDATE reports SET user_id = NULL WHERE user_id = ?", (user_id,))
    c.execute("DELETE FROM users WHERE id = ?", (user_id,))
    conn.commit()
    conn.close()


def get_admin_stats() -> dict:
    conn = _connect()
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM users")
    user_count = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM reports")
    report_count = c.fetchone()[0]
    c.execute("SELECT AVG(risk_score) FROM reports WHERE risk_score IS NOT NULL")
    avg_score = c.fetchone()[0] or 0
    c.execute("SELECT COUNT(*) FROM reports WHERE risk_level = 'Critical'")
    critical = c.fetchone()[0]
    conn.close()
    return {
        "users": user_count,
        "reports": report_count,
        "avg_score": round(avg_score, 1),
        "critical": critical,
    }


# ── Report CRUD ───────────────────────────────────────────────────────────────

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
    user_id: int = None,
) -> int:
    """Save a report and return its ID."""
    conn = _connect()
    c = conn.cursor()
    c.execute(
        """
        INSERT INTO reports (
            created_at, user_id, patient_name, patient_age, patient_sex,
            symptoms, medications, raw_text, analysis_text,
            recommendations, risk_score, risk_level, parameters_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            user_id,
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


def get_all_reports(user_id: int = None) -> list:
    """Return reports ordered newest first. Filter by user_id if given."""
    conn = _connect()
    c = conn.cursor()
    if user_id is not None:
        c.execute(
            """
            SELECT id, created_at, patient_name, patient_age, patient_sex,
                   risk_score, risk_level, user_id
            FROM reports
            WHERE user_id = ?
            ORDER BY id DESC
            """,
            (user_id,),
        )
    else:
        c.execute(
            """
            SELECT r.id, r.created_at, r.patient_name, r.patient_age, r.patient_sex,
                   r.risk_score, r.risk_level, r.user_id,
                   u.name AS user_name, u.email AS user_email
            FROM reports r
            LEFT JOIN users u ON u.id = r.user_id
            ORDER BY r.id DESC
            """
        )
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return rows


def get_report_by_id(report_id: int) -> dict | None:
    """Return a single full report including parsed parameters list."""
    conn = _connect()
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
    conn = _connect()
    c = conn.cursor()
    c.execute("DELETE FROM reports WHERE id = ?", (report_id,))
    conn.commit()
    conn.close()


# ── Trend queries ─────────────────────────────────────────────────────────────

def get_trends(user_id: int, param_names: list) -> dict:
    """
    Extract requested parameters across all reports for a user, ordered by date.
    Matches by: exact name, word-contains, or parenthesised abbreviation.
    """
    conn = _connect()
    c = conn.cursor()
    c.execute(
        """
        SELECT id, created_at, parameters_json
        FROM reports
        WHERE user_id = ?
        ORDER BY id ASC
        """,
        (user_id,),
    )
    rows = c.fetchall()
    conn.close()

    dates      = []
    report_ids = []
    series     = {p: [] for p in param_names}

    import re

    def _match(stored_name: str, search: str) -> bool:
        """Return True if `search` matches `stored_name` by any heuristic."""
        s = stored_name.lower().strip()
        q = search.lower().strip()
        if q == s:
            return True
        # Match abbreviation inside parentheses e.g. 'wbc' in 'White Blood Cell (WBC)'
        abbr = re.findall(r'\(([^)]+)\)', s)
        if any(q == a.strip() for a in abbr):
            return True
        # Match if search term is a word/prefix contained in the full name
        # e.g. 'hemoglobin' in 'hemoglobin (hgb)'
        if q in s.split('(')[0].strip():
            return True
        # Match if every word in search is present in the stored name
        words = q.split()
        if words and all(w in s for w in words):
            return True
        return False

    # Build date labels — append report index when dates collide
    date_counts: dict = {}
    for d in [row["created_at"][:10] for row in rows]:
        date_counts[d] = date_counts.get(d, 0) + 1

    date_index: dict = {}
    for row in rows:
        d = row["created_at"][:10]
        params = json.loads(row["parameters_json"] or "[]")
        if date_counts[d] > 1:
            date_index[d] = date_index.get(d, 0) + 1
            label = f"{d} #{date_index[d]}"
        else:
            label = d
        dates.append(label)
        report_ids.append(row["id"])
        for pname in param_names:
            val = None
            for p in params:
                stored = (p.get("name") or "").strip()
                if _match(stored, pname):
                    val = p.get("value_num")
                    break
            series[pname].append(val)

    return {"dates": dates, "report_ids": report_ids, "series": series}


