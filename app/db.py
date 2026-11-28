"""SQLite storage for match results."""

import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from app.schemas import MatchResult

SCHEMA = """
CREATE TABLE IF NOT EXISTS matches (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at  TEXT    NOT NULL,
    provider    TEXT    NOT NULL,
    job_title   TEXT,
    company     TEXT,
    match_score INTEGER NOT NULL,
    verdict     TEXT    NOT NULL,
    result_json TEXT    NOT NULL
)
"""


def connect(db_path: str) -> sqlite3.Connection:
    if db_path != ":memory:":
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute(SCHEMA)
    return conn


def save_match(
    db_path: str,
    *,
    provider: str,
    job_title: str | None,
    company: str | None,
    result: MatchResult,
) -> tuple[int, str]:
    created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with closing(connect(db_path)) as conn, conn:
        cursor = conn.execute(
            "INSERT INTO matches (created_at, provider, job_title, company, match_score, verdict, result_json) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (created_at, provider, job_title, company, result.match_score, result.verdict, result.model_dump_json()),
        )
        return cursor.lastrowid, created_at


def list_matches(db_path: str, limit: int = 20) -> list[dict]:
    with closing(connect(db_path)) as conn:
        rows = conn.execute(
            "SELECT id, created_at, provider, job_title, company, match_score, verdict "
            "FROM matches ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(row) for row in rows]


def get_match(db_path: str, match_id: int) -> dict | None:
    with closing(connect(db_path)) as conn:
        row = conn.execute("SELECT * FROM matches WHERE id = ?", (match_id,)).fetchone()
    if row is None:
        return None
    data = dict(row)
    data["result"] = json.loads(data.pop("result_json"))
    return data


def load_dataframe(db_path: str) -> pd.DataFrame:
    """Load all matches into a DataFrame, with missing_skills parsed into a list column."""
    with closing(connect(db_path)) as conn:
        df = pd.read_sql_query("SELECT * FROM matches", conn)
    if df.empty:
        df["missing_skills"] = pd.Series(dtype=object)
        return df
    df["missing_skills"] = df["result_json"].map(lambda raw: json.loads(raw).get("missing_skills", []))
    return df.drop(columns=["result_json"])
