import json
import os
import sqlite3
from datetime import datetime
from typing import Any, Dict, List, Optional


def get_connection(db_path: str) -> sqlite3.Connection:
    """Create a SQLite connection with row factory and foreign keys enabled."""
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path: str) -> None:
    """Initialize SQLite tables if they do not exist."""
    with get_connection(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS datasets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                source_type TEXT NOT NULL DEFAULT 'upload',
                uploaded_at TEXT NOT NULL,
                row_count INTEGER NOT NULL,
                total_received INTEGER NOT NULL,
                total_completed INTEGER NOT NULL,
                total_pending INTEGER NOT NULL,
                completion_rate REAL NOT NULL,
                avg_processing_days REAL NOT NULL,
                is_active INTEGER NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS workload_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                dataset_id INTEGER NOT NULL,
                department TEXT NOT NULL,
                received INTEGER NOT NULL,
                completed INTEGER NOT NULL,
                pending INTEGER NOT NULL,
                processing_days REAL NOT NULL,
                FOREIGN KEY (dataset_id) REFERENCES datasets(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                dataset_id INTEGER,
                dataset_name TEXT NOT NULL,
                title TEXT NOT NULL,
                tone TEXT NOT NULL DEFAULT 'executive',
                ai_engine TEXT NOT NULL,
                narrative_summary TEXT NOT NULL,
                narrative_json TEXT NOT NULL,
                metrics_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (dataset_id) REFERENCES datasets(id) ON DELETE SET NULL
            );
            """
        )


def save_dataset(
    db_path: str,
    filename: str,
    source_type: str,
    records: List[Dict[str, Any]],
    summary: Dict[str, Any],
) -> int:
    """Persist a validated dataset and mark it as the active dataset."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection(db_path) as conn:
        conn.execute("UPDATE datasets SET is_active = 0;")
        cursor = conn.execute(
            """
            INSERT INTO datasets (
                filename, source_type, uploaded_at, row_count,
                total_received, total_completed, total_pending,
                completion_rate, avg_processing_days, is_active
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
            """,
            (
                filename,
                source_type,
                now,
                len(records),
                int(summary["total_received"]),
                int(summary["total_completed"]),
                int(summary["total_pending"]),
                float(summary["completion_rate"]),
                float(summary["avg_processing_days"]),
            ),
        )
        dataset_id = cursor.lastrowid
        conn.executemany(
            """
            INSERT INTO workload_records (
                dataset_id, department, received, completed, pending, processing_days
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    dataset_id,
                    str(row["Department"]),
                    int(row["Received"]),
                    int(row["Completed"]),
                    int(row["Pending"]),
                    float(row["Processing_Days"]),
                )
                for row in records
            ],
        )
        return int(dataset_id)


def get_dataset_records(db_path: str, dataset_id: int) -> List[Dict[str, Any]]:
    """Fetch raw workload rows for a dataset formatted for Pandas processing."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT department AS Department,
                   received AS Received,
                   completed AS Completed,
                   pending AS Pending,
                   processing_days AS Processing_Days
            FROM workload_records
            WHERE dataset_id = ?
            ORDER BY id ASC
            """,
            (dataset_id,),
        ).fetchall()
    return [dict(r) for r in rows]


def get_active_dataset(db_path: str) -> Optional[Dict[str, Any]]:
    """Return the active dataset metadata and its records, or None if none exist."""
    with get_connection(db_path) as conn:
        ds = conn.execute(
            "SELECT * FROM datasets WHERE is_active = 1 ORDER BY id DESC LIMIT 1"
        ).fetchone()
        if ds is None:
            ds = conn.execute("SELECT * FROM datasets ORDER BY id DESC LIMIT 1").fetchone()
        if ds is None:
            return None
        dataset_dict = dict(ds)
    dataset_dict["records"] = get_dataset_records(db_path, dataset_dict["id"])
    return dataset_dict


def get_dataset_by_id(db_path: str, dataset_id: int) -> Optional[Dict[str, Any]]:
    """Return a specific dataset by ID with its records."""
    with get_connection(db_path) as conn:
        ds = conn.execute("SELECT * FROM datasets WHERE id = ?", (dataset_id,)).fetchone()
        if ds is None:
            return None
        dataset_dict = dict(ds)
    dataset_dict["records"] = get_dataset_records(db_path, dataset_id)
    return dataset_dict


def list_datasets(db_path: str) -> List[Dict[str, Any]]:
    """List all uploaded datasets sorted by most recent first."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM datasets ORDER BY is_active DESC, id DESC"
        ).fetchall()
    return [dict(r) for r in rows]


def set_active_dataset(db_path: str, dataset_id: int) -> bool:
    """Set a previously uploaded dataset as active."""
    with get_connection(db_path) as conn:
        exists = conn.execute("SELECT id FROM datasets WHERE id = ?", (dataset_id,)).fetchone()
        if exists is None:
            return False
        conn.execute("UPDATE datasets SET is_active = 0;")
        conn.execute("UPDATE datasets SET is_active = 1 WHERE id = ?", (dataset_id,))
    return True


def delete_dataset(db_path: str, dataset_id: int) -> bool:
    """Delete a dataset and re-activate the latest remaining dataset if needed."""
    with get_connection(db_path) as conn:
        target = conn.execute(
            "SELECT is_active FROM datasets WHERE id = ?", (dataset_id,)
        ).fetchone()
        if target is None:
            return False
        was_active = bool(target["is_active"])
        conn.execute("DELETE FROM datasets WHERE id = ?", (dataset_id,))
        if was_active:
            latest = conn.execute("SELECT id FROM datasets ORDER BY id DESC LIMIT 1").fetchone()
            if latest:
                conn.execute("UPDATE datasets SET is_active = 1 WHERE id = ?", (latest["id"],))
    return True


def save_report(
    db_path: str,
    dataset_id: Optional[int],
    dataset_name: str,
    title: str,
    tone: str,
    ai_engine: str,
    narrative_summary: str,
    narrative_data: Dict[str, Any],
    metrics_data: Dict[str, Any],
) -> int:
    """Save a generated narrative report into SQLite history."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO reports (
                dataset_id, dataset_name, title, tone, ai_engine,
                narrative_summary, narrative_json, metrics_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                dataset_id,
                dataset_name,
                title,
                tone,
                ai_engine,
                narrative_summary,
                json.dumps(narrative_data),
                json.dumps(metrics_data),
                now,
            ),
        )
        return int(cursor.lastrowid)


def list_reports(db_path: str) -> List[Dict[str, Any]]:
    """Return report history sorted newest first."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT id, dataset_id, dataset_name, title, tone, ai_engine,
                   narrative_summary, created_at
            FROM reports
            ORDER BY id DESC
            """
        ).fetchall()
    return [dict(r) for r in rows]


def get_report_by_id(db_path: str, report_id: int) -> Optional[Dict[str, Any]]:
    """Fetch full report details including parsed narrative and metrics JSON."""
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT * FROM reports WHERE id = ?", (report_id,)).fetchone()
    if row is None:
        return None
    report = dict(row)
    report["narrative"] = json.loads(report.pop("narrative_json"))
    report["metrics"] = json.loads(report.pop("metrics_json"))
    return report


def delete_report(db_path: str, report_id: int) -> bool:
    """Delete a saved report from history."""
    with get_connection(db_path) as conn:
        cursor = conn.execute("DELETE FROM reports WHERE id = ?", (report_id,))
        return cursor.rowcount > 0
