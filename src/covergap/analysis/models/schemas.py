"""Data contracts. The model fills the `Draft*` types; code turns them into trusted types."""

from enum import StrEnum

from pydantic import BaseModel, Field, computed_field


class Module(StrEnum):
    OPERATIONS = "operations"
    WORKFORCE = "workforce"


class FactKind(StrEnum):
    ACTIVITY = "activity"
    ASSET = "asset"
    HAZARD = "hazard"
    INCIDENT = "incident"
    CONTROL = "control"
    EXISTING_COVER = "existing_cover"


class Cover(StrEnum):
    EMPLOYERS_LIABILITY = "employers_liability"
    PUBLIC_LIABILITY = "public_liability"
    PRODUCT_LIABILITY = "product_liability"
    PROPERTY = "property"
    BUSINESS_INTERRUPTION = "business_interruption"
    MACHINERY_BREAKDOWN = "machinery_breakdown"
    STOCK_DETERIORATION = "stock_deterioration"
    MARINE_CARGO = "marine_cargo"
    TRADE_CREDIT = "trade_credit"
    CYBER = "cyber"
    GROUP_PERSONAL_ACCIDENT = "group_personal_accident"
    OTHER = "other"


class CoverStatus(StrEnum):
    EVIDENCED = "evidenced"
    NOT_EVIDENCED = "not_evidenced"
    UNCLEAR = "unclear"


class Level(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    UNKNOWN = "unknown"


class DraftFact(BaseModel):
    module: Module
    kind: FactKind
    statement: str = Field(description="One neutral sentence, no inference beyond the quote.")
    job_group: str | None = Field(description="Job group exposed, never a named person.")
    page: int = Field(description="Page number from the <page> tag containing the quote.")
    quote: str = Field(description="Verbatim, contiguous text copied from that page.")
    covers: list[Cover] = Field(
        default=[],
        description="For existing_cover only: the covers that the passage names. Empty for a general "
        "statement, such as 'comprehensive insurance', and for every other kind.",
    )


class DraftFacts(BaseModel):
    facts: list[DraftFact]


class DraftFinding(BaseModel):
    title: str
    module: Module
    job_group: str | None
    potential_loss: str
    severity: Level
    likelihood: Level
    cover: Cover
    cover_status: CoverStatus
    rationale: str
    risk_fact_ids: list[str] = Field(description="Facts that show the exposure.")
    control_fact_ids: list[str] = Field(description="Facts that show controls in place.")
    cover_fact_ids: list[str] = Field(description="Facts that show existing cover.")
    question: str | None = Field(
        description="Follow-up question for the client if data is missing."
    )
    broker_angle: str = Field(
        default="",
        description="One sentence: why this weakness is worth raising with the client now, using "
        "only the cited facts.",
    )


class DraftAssessment(BaseModel):
    findings: list[DraftFinding]
    missing_information: list[str]


class Page(BaseModel):
    number: int
    text: str


class Document(BaseModel):
    id: str
    name: str
    pages: list[Page]
    source_url: str | None = None

    def page(self, number: int) -> Page | None:
        return next((p for p in self.pages if p.number == number), None)

    @computed_field
    @property
    def unreadable_pages(self) -> list[int]:
        return [p.number for p in self.pages if len(p.text.strip()) < 20]


class Fact(DraftFact):
    id: str
    doc_id: str


class RejectedFact(BaseModel):
    doc_id: str
    fact: DraftFact
    reason: str


class Decision(StrEnum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"


class Finding(DraftFinding):
    id: str
    warnings: list[str] = []
    note: str = ""  # written by code, never by the model
    decision: Decision = Decision.PENDING
    broker_note: str = ""


class Usage(BaseModel):
    input_tokens: int = 0
    output_tokens: int = 0
    calls: int = 0

    def add(self, other: "Usage") -> "Usage":
        return Usage(
            input_tokens=self.input_tokens + other.input_tokens,
            output_tokens=self.output_tokens + other.output_tokens,
            calls=self.calls + other.calls,
        )


class Analysis(BaseModel):
    facts: list[Fact]
    rejected_facts: list[RejectedFact]
    findings: list[Finding]
    dropped_findings: list[str]
    unused_workforce_fact_ids: list[str] = []
    missing_information: list[str]
    usage: Usage
    engine: str
