"""
tests/test_database.py
Tests for the SQLite database layer – no LLM calls.
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest
from app import database as db


@pytest.fixture(scope="module")
def tmp_db(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("db") / "test_trials.db"
    db.seed_database(tmp)
    return tmp


def test_seed_creates_rows(tmp_db):
    rows = db.query_trials(db_path=None)
    # Patch to use tmp db
    import sqlite3
    conn = sqlite3.connect(str(tmp_db))
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM clinical_trials")
    count = cur.fetchone()[0]
    conn.close()
    assert count == 5


def test_query_by_indication(tmp_db):
    # Use module-level query (default settings.sql_db_path won't work; monkeypatch)
    from app.config import settings
    original = settings.sql_db_path
    settings.sql_db_path = tmp_db
    rows = db.query_trials(indication="lung cancer")
    settings.sql_db_path = original
    assert any("lung" in r["indication"].lower() or "NSCLC" in r["indication"] for r in rows)


def test_query_by_status(tmp_db):
    from app.config import settings
    original = settings.sql_db_path
    settings.sql_db_path = tmp_db
    rows = db.query_trials(status="completed")
    settings.sql_db_path = original
    assert all(r["status"].lower() == "completed" for r in rows)
    assert len(rows) == 2


def test_get_trial_by_id(tmp_db):
    from app.config import settings
    original = settings.sql_db_path
    settings.sql_db_path = tmp_db
    row = db.get_trial_by_id("CT-001")
    settings.sql_db_path = original
    assert row is not None
    assert row["trial_id"] == "CT-001"
    assert row["enrollment_n"] == 612


def test_get_missing_trial(tmp_db):
    from app.config import settings
    original = settings.sql_db_path
    settings.sql_db_path = tmp_db
    row = db.get_trial_by_id("DOES-NOT-EXIST")
    settings.sql_db_path = original
    assert row is None
