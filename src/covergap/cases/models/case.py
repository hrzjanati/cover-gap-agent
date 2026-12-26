"""A company under review, with its documents, its analysis and the broker's sign-off."""

from datetime import UTC, datetime
from uuid import uuid4

from pydantic import BaseModel, Field, computed_field

from covergap.analysis.models.schemas import Analysis, Decision, Document
from covergap.cases.models.risk import Profile, profile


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

    def decide(self, finding_id: str, decision: Decision, note: str) -> bool:
        """Record a decision. Any change needs a fresh sign-off. False if there is no such finding."""
        finding = next((f for f in self.analysis.findings if f.id == finding_id), None)
        if finding is None:
            return False
        finding.decision, finding.broker_note = decision, note.strip()
        self.approved_at = None
        return True

    def approve(self) -> bool:
        """Sign off, unless a finding still needs a decision."""
        if any(f.decision is Decision.PENDING for f in self.analysis.findings):
            return False
        self.approved_at = datetime.now(UTC)
        return True
