"""Turns findings into a simple risk profile. Plain arithmetic, no model involved.

The index ranks what to look at first. It is not the probability of an accident or a claim.
"""

from pydantic import BaseModel

from covergap.analysis.models.schemas import Cover, Decision, Finding, Level, Module

SCORE = {Level.LOW: 1, Level.MEDIUM: 2, Level.HIGH: 3}
GOODS = {Cover.PRODUCT_LIABILITY, Cover.STOCK_DETERIORATION, Cover.MARINE_CARGO}
AREAS = ("people", "goods", "operations")
TOP = 3  # an area is judged by its worst findings, so small ones cannot dilute them


class Gauge(BaseModel):
    name: str
    index: int | None  # 0 to 100, or None when nothing could be scored
    caution: str
    findings: int


class Profile(BaseModel):
    overall: Gauge
    areas: list[Gauge]
    job_groups: list[Gauge]
    unscored: int


def area(finding: Finding) -> str:
    if finding.module is Module.WORKFORCE:
        return "people"
    return "goods" if finding.cover in GOODS else "operations"


def score(finding: Finding) -> int | None:
    """Severity times likelihood, from 1 to 9. None when either is unknown."""
    if Level.UNKNOWN in (finding.severity, finding.likelihood):
        return None
    return SCORE[finding.severity] * SCORE[finding.likelihood]


def caution(index: int | None) -> str:
    if index is None:
        return "not scored"
    if index >= 60:
        return "high caution"
    return "extra care" if index >= 30 else "routine care"


def gauge(name: str, findings: list[Finding]) -> Gauge:
    scores = sorted((s for f in findings if (s := score(f)) is not None), reverse=True)[:TOP]
    index = round(100 * sum(scores) / (9 * len(scores))) if scores else None
    return Gauge(name=name, index=index, caution=caution(index), findings=len(findings))


def profile(findings: list[Finding]) -> Profile:
    kept = [f for f in findings if f.decision is not Decision.REJECTED]
    groups: dict[str, list[Finding]] = {}
    for f in kept:
        if area(f) == "people":
            groups.setdefault((f.job_group or "All workers").strip().capitalize(), []).append(f)
    gauges = [gauge(name, members) for name, members in groups.items()]
    return Profile(
        overall=gauge("overall", kept),
        areas=[gauge(name, [f for f in kept if area(f) == name]) for name in AREAS],
        job_groups=sorted(gauges, key=lambda g: -(g.index or 0)),
        unscored=sum(score(f) is None for f in kept),
    )
