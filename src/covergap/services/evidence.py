"""Deterministic checks between the model and the broker. No model output is trusted here."""

import re
import unicodedata

from ..models.schemas import (
    Cover,
    CoverStatus,
    Document,
    DraftFact,
    DraftFinding,
    Fact,
    FactKind,
    Finding,
    Level,
    Module,
)

MIN_QUOTE = 12
EL_NOTE = (
    "Employers' liability insurance is compulsory for most employers in Great Britain "
    "(gov.uk/employers-liability-insurance). Treat this as a question about limits and excluded "
    "workers, not as a sign that cover is missing."
)
INFERRED = "The exposure is inferred from a control, not stated. Confirm it with the client."
EXPOSURE = {FactKind.ACTIVITY, FactKind.ASSET, FactKind.HAZARD, FactKind.INCIDENT}
_LEVELS = {Level.HIGH: 3, Level.MEDIUM: 2, Level.UNKNOWN: 1.5, Level.LOW: 1}
_QUOTES = str.maketrans(
    {
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2013": "-",
        "\u2014": "-",
        "\u00ad": "",
    }
)


def normalise(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).translate(_QUOTES)
    text = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", text)
    return re.sub(r"\s+", " ", text).strip().lower()


def check_fact(fact: DraftFact, doc: Document) -> str | None:
    """Return why the fact is not supported by its page, or None when it is."""
    page = doc.page(fact.page)
    if page is None:
        return f"page {fact.page} does not exist"
    quote = normalise(fact.quote)
    if len(quote) < MIN_QUOTE:
        return "quote is too short to be evidence"
    if quote in normalise(page.text):
        return None
    elsewhere = [p.number for p in doc.pages if quote in normalise(p.text)]
    if elsewhere:
        return f"quote is on page {elsewhere[0]}, not page {fact.page}"
    return "quote was not found in the document"


def check_finding(draft: DraftFinding, facts: dict[str, Fact], number: int) -> Finding | str:
    """Return a trusted finding, or the reason it was dropped."""
    warnings: list[str] = []

    def keep(ids: list[str], allowed: set[FactKind], label: str) -> list[str]:
        good = [i for i in dict.fromkeys(ids) if i in facts and facts[i].kind in allowed]
        if len(good) < len(set(ids)):
            warnings.append(f"Removed {label} references that did not match a verified fact.")
        return good

    data = draft.model_dump()
    data["risk_fact_ids"] = keep(draft.risk_fact_ids, EXPOSURE, "exposure")
    data["control_fact_ids"] = keep(draft.control_fact_ids, {FactKind.CONTROL}, "control")
    data["cover_fact_ids"] = keep(draft.cover_fact_ids, {FactKind.EXISTING_COVER}, "cover")
    if not data["risk_fact_ids"]:
        # A dust extractor implies dust, but the document did not say anyone was exposed to it.
        implied = [i for i in draft.risk_fact_ids if i in facts and facts[i].kind == "control"]
        data["control_fact_ids"] = list(dict.fromkeys(data["control_fact_ids"] + implied))
        if any(facts[i].covers for i in data["cover_fact_ids"]):
            warnings.append("Based on policy wording only. No exposure was cited.")
        elif data["control_fact_ids"]:
            warnings = [INFERRED]
        else:
            return f"{draft.title}: no verified evidence of an exposure or a policy problem"

    named = [i for i in data["cover_fact_ids"] if draft.cover in facts[i].covers]
    policies = [f for f in facts.values() if f.kind is FactKind.EXISTING_COVER]
    general = [f.id for f in policies if not f.covers]
    if draft.cover_status is CoverStatus.EVIDENCED and not named:
        data["cover_status"] = CoverStatus.UNCLEAR
        warnings.append("No cited policy fact names this cover, so the status was set to unclear.")
    # The same general statement must not leave one cover unclear and another not evidenced.
    if draft.cover_status is CoverStatus.NOT_EVIDENCED and general:
        data["cover_status"] = CoverStatus.UNCLEAR
        data["cover_fact_ids"] = list(dict.fromkeys(data["cover_fact_ids"] + general[:1]))
    if (
        draft.cover is Cover.EMPLOYERS_LIABILITY
        and data["cover_status"] is not CoverStatus.EVIDENCED
        and not any(draft.cover in f.covers for f in policies)
    ):
        data["note"] = EL_NOTE
    return Finding(id=f"R{number}", warnings=warnings, **data)


def rank(finding: Finding) -> tuple:
    """Most useful to the broker first: big and likely losses, then doubtful cover."""
    size = _LEVELS[finding.severity] * _LEVELS[finding.likelihood]
    return (
        INFERRED in finding.warnings,
        -size,
        finding.cover_status is CoverStatus.EVIDENCED,
        finding.module is not Module.WORKFORCE,
        -len(finding.risk_fact_ids),
    )


def unused_workforce(findings: list[DraftFinding], facts: list[Fact]) -> list[str]:
    cited = {i for f in findings for i in f.risk_fact_ids + f.cover_fact_ids}
    return [
        f.id
        for f in facts
        if f.module is Module.WORKFORCE and f.kind in EXPOSURE and f.id not in cited
    ]
