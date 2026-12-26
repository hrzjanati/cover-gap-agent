"""Cases as JSON rows in SQLite. Only extracted page text is kept, never the uploaded PDF."""

import os
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from pydantic import BaseModel, Field, computed_field

from .risk import Profile, profile
from .schemas import Analysis, Document


class Case(BaseModel):
    id: str = Field(default_factory=lambda: uuid4().hex)
    company: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    approved_at: datetime | None = None
    documents: list[Document]
    analysis: Analysis

    @computed_field
    @property
    def risk(self) -> Profile:
        """Worked out on every read, so it follows the broker's decisions."""
        return profile(self.analysis.findings)


class Store:
    def __init__(self, path: str | None = None):
        self.path = Path(path or os.getenv("COVERGAP_DB", "data/covergap.db"))
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._db() as db:
            db.execute("CREATE TABLE IF NOT EXISTS cases (id TEXT PRIMARY KEY, body TEXT NOT NULL)")

    def _db(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path)

    def save(self, case: Case) -> None:
        with self._db() as db:
            db.execute(
                "INSERT OR REPLACE INTO cases VALUES (?, ?)", (case.id, case.model_dump_json())
            )

    def get(self, case_id: str) -> Case | None:
        with self._db() as db:
            row = db.execute("SELECT body FROM cases WHERE id = ?", (case_id,)).fetchone()
        return Case.model_validate_json(row[0]) if row else None

    def list(self) -> list[Case]:
        with self._db() as db:
            rows = db.execute("SELECT body FROM cases").fetchall()
        cases = [Case.model_validate_json(r[0]) for r in rows]
        return sorted(cases, key=lambda c: c.created_at, reverse=True)

    def delete(self, case_id: str) -> None:
        with self._db() as db:
            db.execute("DELETE FROM cases WHERE id = ?", (case_id,))
