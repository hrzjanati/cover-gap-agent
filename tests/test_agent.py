import json
from pathlib import Path

import pytest
from run import score

from covergap.evidence import check_fact, check_finding
from covergap.graph import analyse
from covergap.ingest import IngestError, read_pdf
from covergap.prompts import EXTRACT_SYSTEM
from covergap.schemas import (
    Document,
    DraftAssessment,
    DraftFact,
    DraftFacts,
    DraftFinding,
    Fact,
    Page,
    Usage,
)
from covergap.stub import ASSESSMENT, StubLLM

DOC = Document(
    id="D1",
    name="a.pdf",
    pages=[
        Page(number=1, text="Staff lift heavy\nboxes by hand."),
        Page(number=2, text="The worker\u2019s route is un-\nmarked."),
    ],
)


def draft(quote, page=1, kind="hazard"):
    return DraftFact(
        module="workforce", kind=kind, statement="s", job_group=None, page=page, quote=quote
    )


def test_quote_matches_across_line_breaks_and_typography():
    assert check_fact(draft("Staff lift heavy boxes by hand."), DOC) is None
    assert check_fact(draft("The worker's route is unmarked.", 2), DOC) is None


@pytest.mark.parametrize(
    ("quote", "page", "reason"),
    [
        ("Staff lift light boxes by hand.", 1, "not found"),
        ("Staff lift heavy boxes by hand.", 2, "on page 1"),
        ("Staff lift heavy boxes by hand.", 9, "does not exist"),
        ("Staff", 1, "too short"),
    ],
)
def test_unsupported_quotes_are_refused(quote, page, reason):
    assert reason in check_fact(draft(quote, page), DOC)


def finding(**changes):
    return DraftFinding.model_validate(
        {**ASSESSMENT["findings"][0], "risk_fact_ids": ["F1"], "cover_fact_ids": [], **changes}
    )


def test_finding_needs_verified_exposure_and_cover_needs_evidence():
    facts = {"F1": Fact(id="F1", doc_id="D1", **draft("Staff lift heavy boxes").model_dump())}
    assert "no verified evidence" in check_finding(finding(risk_fact_ids=["F99"]), facts, 1)
    checked = check_finding(finding(cover_status="evidenced", cover_fact_ids=["F1"]), facts, 1)
    assert checked.cover_status == "unclear"
    assert len(checked.warnings) == 2


class RepairingLLM:
    name = "test"

    def __init__(self):
        self.prompts = []

    def structured(self, system, prompt, schema):
        self.prompts.append(prompt)
        if system != EXTRACT_SYSTEM:
            return DraftAssessment(findings=[], missing_information=[]), Usage(calls=1)
        quote = "Staff lift heavy boxes" if "An earlier attempt" in prompt else "Staff juggle boxes"
        return DraftFacts(facts=[draft(quote)]), Usage(calls=1)


def test_failed_quote_gets_one_repair_round():
    llm = RepairingLLM()
    result = analyse([DOC], llm)
    assert [f.quote for f in result.facts] == ["Staff lift heavy boxes"]
    assert len(result.rejected_facts) == 1
    assert result.usage.calls == len(llm.prompts) == 3


def test_sample_rejects_the_invented_quote(northmoor):
    result = analyse(northmoor, StubLLM())
    assert len(result.facts) == 12
    assert [r.fact.statement for r in result.rejected_facts] == ["The factory flooded last year."]
    assert not any(f.warnings for f in result.findings)


def test_scorer_reports_misses_and_leaks(northmoor):
    gold = json.loads((Path(__file__).parents[1] / "evals/gold.json").read_text())["northmoor"]
    result = analyse(northmoor, StubLLM())
    result.missing_information.append("Janet Example")
    row = score(gold, northmoor, result)
    assert row["leaks"] == ["janet example"]
    assert row["missed_findings"] == ["repetitive lifting", "system outage", "customer default"]
    assert row["status_accuracy"] == 1.0


def test_gold_evidence_exists_in_the_documents():
    from run import load_case

    from covergap.evidence import normalise

    gold = json.loads((Path(__file__).parents[1] / "evals/gold.json").read_text())
    for name, target in gold.items():
        docs = {d.name: d for d in load_case(name)}
        for doc, page, text in target["facts"] + [f["evidence"] for f in target["findings"]]:
            assert normalise(text) in normalise(docs[doc].page(page).text), (doc, page, text)


def test_non_pdf_is_refused():
    with pytest.raises(IngestError, match="not a PDF"):
        read_pdf(b"hello", "x.pdf", "D1")
