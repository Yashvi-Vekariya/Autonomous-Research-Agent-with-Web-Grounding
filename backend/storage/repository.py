"""SQLite-backed report persistence."""

import json
import sqlite3
from pathlib import Path

from backend.core.config import get_settings
from backend.models.schemas import ResearchReport


class ReportRepository:
    """Store and retrieve research reports for multi-user sessions."""

    def __init__(self, db_path: str | None = None) -> None:
        settings = get_settings()
        self.path = Path(db_path or settings.sqlite_path)
        self.path.parent.mkdir(parents=True, exist_ok=True) if self.path.parent != Path(".") else None
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path)

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS reports (
                    id TEXT PRIMARY KEY,
                    query TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def save(self, report: ResearchReport) -> None:
        payload = report.model_dump_json()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO reports(id, query, payload, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (report.id, report.query, payload, report.created_at.isoformat()),
            )
            conn.commit()

    def get(self, report_id: str) -> ResearchReport | None:
        with self._connect() as conn:
            row = conn.execute("SELECT payload FROM reports WHERE id = ?", (report_id,)).fetchone()
        if not row:
            return None
        return ResearchReport.model_validate(json.loads(row[0]))

