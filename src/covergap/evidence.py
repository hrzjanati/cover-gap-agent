"""Deterministic checks between the model and the broker. No model output is trusted here."""

import re
import unicodedata

from .schemas import (
    CoverStatus,
    Document,
    DraftFact,
    DraftFinding,
    Fact,
    FactKind,
    Finding,
)

MIN_QUOTE = 12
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

    exposure = {FactKind.ACTIVITY, FactKind.ASSET, FactKind.HAZARD, FactKind.INCIDENT}
    data = draft.model_dump()
    data["risk_fact_ids"] = keep(draft.risk_fact_ids, exposure, "exposure")
    data["control_fact_ids"] = keep(draft.control_fact_ids, {FactKind.CONTROL}, "control")
    data["cover_fact_ids"] = keep(draft.cover_fact_ids, {FactKind.EXISTING_COVER}, "cover")
    if not data["risk_fact_ids"] and not data["cover_fact_ids"]:
        return f"{draft.title}: no verified evidence of an exposure or a policy problem"
    if not data["risk_fact_ids"]:
        warnings.append("Based on policy wording only. No exposure was cited.")
    if draft.cover_status is CoverStatus.EVIDENCED and not data["cover_fact_ids"]:
        data["cover_status"] = CoverStatus.UNCLEAR
        warnings.append("Cover was claimed without evidence, so the status was set to unclear.")
    return Finding(id=f"R{number}", warnings=warnings, **data)
