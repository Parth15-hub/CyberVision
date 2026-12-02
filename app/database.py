import sqlite3
from contextlib import contextmanager
from app.config import DATABASE_PATH
from app.models import (
    ScanRun,
    Finding,
    Verdict
)


@contextmanager
def get_connection():

    connection = sqlite3.connect(
        DATABASE_PATH
    )

    connection.row_factory = sqlite3.Row
    connection.execute(
        "PRAGMA foreign_keys = ON"
    )

    try:
        yield connection
        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def initialize_database():
    with get_connection() as connection:
        connection.executescript("""
            CREATE TABLE IF NOT EXISTS scan_runs (
                run_id TEXT PRIMARY KEY,
                target TEXT NOT NULL,
                mode TEXT NOT NULL,
                status TEXT NOT NULL,
                started_at TEXT NOT NULL,
                completed_at TEXT
            );

            CREATE TABLE IF NOT EXISTS findings (
                finding_id TEXT PRIMARY KEY,
                run_id TEXT NOT NULL,
                vulnerability_type TEXT NOT NULL,
                severity TEXT NOT NULL,
                url TEXT NOT NULL,
                data_json TEXT NOT NULL,
                FOREIGN KEY (run_id)
                    REFERENCES scan_runs(run_id)
            );

            CREATE TABLE IF NOT EXISTS verdicts (
                verdict_id TEXT PRIMARY KEY,
                finding_id TEXT NOT NULL,
                status TEXT NOT NULL,
                decision_source TEXT NOT NULL,
                data_json TEXT NOT NULL,
                FOREIGN KEY (finding_id)
                    REFERENCES findings(finding_id)
            );

            CREATE INDEX IF NOT EXISTS idx_findings_run
            ON findings(run_id);
            CREATE INDEX IF NOT EXISTS idx_verdicts_finding
            ON verdicts(finding_id);
        """)

    print("Database initialized successfully.")

def save_scan_run(run: ScanRun):
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO scan_runs (
                run_id,
                target,
                mode,
                status,
                started_at,
                completed_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                run.run_id,
                run.target,
                run.mode.value,
                run.status,
                run.started_at.isoformat(),
                (
                    run.completed_at.isoformat()
                    if run.completed_at
                    else None
                )
            )
        )

def save_finding(finding: Finding):
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO findings (
                finding_id,
                run_id,
                vulnerability_type,
                severity,
                url,
                data_json
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                finding.finding_id,
                finding.run_id,
                finding.vulnerability_type.value,
                finding.severity.value,
                finding.url,
                finding.model_dump_json()
            )
        )

def save_verdict(verdict: Verdict):
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO verdicts (
                verdict_id,
                finding_id,
                status,
                decision_source,
                data_json
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                verdict.verdict_id,
                verdict.finding_id,
                verdict.status.value,
                verdict.decision_source.value,
                verdict.model_dump_json()
            )
        )


def get_scan_runs():
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT *
            FROM scan_runs
            ORDER BY started_at DESC
            """
        ).fetchall()
        return [dict(row) for row in rows]

def get_findings(run_id: str):
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT data_json
            FROM findings
            WHERE run_id = ?
            """,
            (run_id,)
        ).fetchall()

        return [
            Finding.model_validate_json(
                row["data_json"]
            )
            for row in rows
        ]

def get_verdicts(finding_id: str):
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT data_json
            FROM verdicts
            WHERE finding_id = ?
            """,
            (finding_id,)
        ).fetchall()

        return [
            Verdict.model_validate_json(
                row["data_json"]
            )
            for row in rows
        ]

def update_scan_status(
    run_id: str,
    status: str,
    completed_at=None
):

    with get_connection() as connection:
        connection.execute(
            """
            UPDATE scan_runs
            SET status = ?, completed_at = ?
            WHERE run_id = ?
            """,
            (
                status,
                (
                    completed_at.isoformat()
                    if completed_at
                    else None
                ),
                run_id
            )
        )

if __name__ == "__main__":
    initialize_database()