"""
cliniq/app/database.py
Seed and query a lightweight SQLite database with clinical trial metadata.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any, Dict, List

from app.config import settings


# ── Schema & seed data ────────────────────────────────────────────────────────

CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS clinical_trials (
    trial_id        TEXT PRIMARY KEY,
    title           TEXT NOT NULL,
    phase           TEXT,
    status          TEXT,
    sponsor         TEXT,
    indication      TEXT,
    primary_endpoint TEXT,
    enrollment_n    INTEGER,
    start_date      TEXT,
    completion_date TEXT,
    nct_number      TEXT
);
"""

SEED_DATA: List[Dict[str, Any]] = [
    {
        "trial_id": "CT-001",
        "title": "Phase III Study of Drug X in Advanced NSCLC",
        "phase": "Phase III",
        "status": "Completed",
        "sponsor": "AstraZeneca",
        "indication": "Non-Small Cell Lung Cancer",
        "primary_endpoint": "Overall Survival",
        "enrollment_n": 612,
        "start_date": "2021-03-01",
        "completion_date": "2023-11-30",
        "nct_number": "NCT04512345",
    },
    {
        "trial_id": "CT-002",
        "title": "Randomised Trial of Compound Y for Type 2 Diabetes",
        "phase": "Phase II",
        "status": "Active",
        "sponsor": "Novo Nordisk",
        "indication": "Type 2 Diabetes Mellitus",
        "primary_endpoint": "HbA1c reduction at 24 weeks",
        "enrollment_n": 340,
        "start_date": "2022-07-15",
        "completion_date": "2024-06-30",
        "nct_number": "NCT05123456",
    },
    {
        "trial_id": "CT-003",
        "title": "Safety and Efficacy of Agent Z in Rheumatoid Arthritis",
        "phase": "Phase II/III",
        "status": "Recruiting",
        "sponsor": "Pfizer",
        "indication": "Rheumatoid Arthritis",
        "primary_endpoint": "ACR50 response at week 12",
        "enrollment_n": 480,
        "start_date": "2023-01-10",
        "completion_date": "2025-12-31",
        "nct_number": "NCT05234567",
    },
    {
        "trial_id": "CT-004",
        "title": "Biomarker-Driven Study of Immunotherapy in Melanoma",
        "phase": "Phase I/II",
        "status": "Completed",
        "sponsor": "Bristol-Myers Squibb",
        "indication": "Melanoma",
        "primary_endpoint": "Objective Response Rate",
        "enrollment_n": 128,
        "start_date": "2020-05-20",
        "completion_date": "2022-09-01",
        "nct_number": "NCT04345678",
    },
    {
        "trial_id": "CT-005",
        "title": "Cardiovascular Outcomes Trial for Molecule W",
        "phase": "Phase III",
        "status": "Active",
        "sponsor": "Merck",
        "indication": "Heart Failure",
        "primary_endpoint": "MACE composite (death, MI, stroke)",
        "enrollment_n": 5200,
        "start_date": "2022-02-01",
        "completion_date": "2026-01-31",
        "nct_number": "NCT05456789",
    },
]


# ── DB helpers ────────────────────────────────────────────────────────────────

def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    db_path = db_path or settings.sql_db_path
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    return conn


def seed_database(db_path: Path | None = None) -> None:
    """Create table and insert seed rows (idempotent)."""
    conn = get_connection(db_path)
    cur = conn.cursor()
    cur.execute(CREATE_TABLE)

    for row in SEED_DATA:
        cur.execute(
            """
            INSERT OR IGNORE INTO clinical_trials
            (trial_id, title, phase, status, sponsor, indication,
             primary_endpoint, enrollment_n, start_date, completion_date, nct_number)
            VALUES
            (:trial_id, :title, :phase, :status, :sponsor, :indication,
             :primary_endpoint, :enrollment_n, :start_date, :completion_date, :nct_number)
            """,
            row,
        )
    conn.commit()
    conn.close()
    print(f"✓ Database seeded at '{db_path or settings.sql_db_path}'.")


def query_trials(
    indication: str | None = None,
    phase: str | None = None,
    status: str | None = None,
    sponsor: str | None = None,
    nct_number: str | None = None,
) -> List[Dict[str, Any]]:
    """Structured query against the trials metadata table."""
    conn = get_connection()
    conditions, params = [], []

    if indication:
        conditions.append("LOWER(indication) LIKE ?")
        params.append(f"%{indication.lower()}%")
    if phase:
        conditions.append("LOWER(phase) LIKE ?")
        params.append(f"%{phase.lower()}%")
    if status:
        conditions.append("LOWER(status) = ?")
        params.append(status.lower())
    if sponsor:
        conditions.append("LOWER(sponsor) LIKE ?")
        params.append(f"%{sponsor.lower()}%")
    if nct_number:
        conditions.append("nct_number = ?")
        params.append(nct_number)

    sql = "SELECT * FROM clinical_trials"
    if conditions:
        sql += " WHERE " + " AND ".join(conditions)
    sql += " LIMIT 20"

    cur = conn.cursor()
    cur.execute(sql, params)
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def get_trial_by_id(trial_id: str) -> Dict[str, Any] | None:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM clinical_trials WHERE trial_id = ?", (trial_id,))
    row = cur.fetchone()
    conn.close()
    return dict(row) if row else None
