import json
from types import SimpleNamespace

import anthropic
import httpx
import openai
import pytest
from run import HERE, load_case, score

from covergap.analysis.infrastructure import pdf
from covergap.analysis.infrastructure.llm import AvalAILLM, provider_errors
from covergap.analysis.infrastructure.pdf import read_pdf
from covergap.analysis.infrastructure.stub import ASSESSMENT, StubLLM
from covergap.analysis.models.schemas import (
    Document,
    DraftAssessment,
    DraftFact,
    DraftFacts,
    DraftFinding,
    Fact,
    Page,
    Usage,
)
from covergap.analysis.services.analysis import analyse, split
from covergap.analysis.services.evidence import INFERRED, check_fact, check_finding
from covergap.analysis.services.ports import DocumentError, ModelError
from covergap.analysis.services.prompts import EXTRACT_SYSTEM, REVIEW_SYSTEM
from covergap.helpers.text import normalise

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
    policy = draft("Staff lift heavy boxes", kind="existing_cover").model_dump()
    general = {"F2": Fact(id="F2", doc_id="D1", **policy)}
    only_policy = finding(risk_fact_ids=[], cover_fact_ids=["F2"])
    assert "no verified evidence" in check_finding(only_policy, general, 1)
    policy["covers"] = ["employers_liability"]
    expired = {"F2": Fact(id="F2", doc_id="D1", **policy)}
    kept = check_finding(finding(risk_fact_ids=[], cover_fact_ids=["F2"]), expired, 1)
    assert "policy wording only" in kept.warnings[0]
    checked = check_finding(finding(cover_status="evidenced", cover_fact_ids=["F1"]), facts, 1)
    assert checked.cover_status == "unclear"
    assert len(checked.warnings) == 2


def test_general_insurance_statement_gives_every_cover_the_same_status():
    def fact(id, **changes):
        base = draft("The company is insured").model_dump()
        return Fact(id=id, doc_id="D1", **{**base, **changes})

    facts = {"F1": fact("F1"), "F2": fact("F2", kind="existing_cover")}
    for cover in ("product_liability", "employers_liability"):
        checked = check_finding(finding(cover=cover, cover_status="not_evidenced"), facts, 1)
        assert (checked.cover_status, checked.cover_fact_ids) == ("unclear", ["F2"])
    assert "compulsory" in checked.note
    facts["F2"] = fact("F2", kind="existing_cover", covers=["cyber"])
    checked = check_finding(finding(cover="cyber", cover_status="not_evidenced"), facts, 1)
    assert checked.cover_status == "not_evidenced"
    claimed = finding(cover="property", cover_status="evidenced", cover_fact_ids=["F2"])
    assert check_finding(claimed, facts, 1).cover_status == "unclear"


def test_missed_job_group_gets_a_second_look():
    class ForgetfulLLM:
        name = "test"

        def structured(self, system, prompt, schema):
            if system == EXTRACT_SYSTEM:
                return DraftFacts(facts=[draft("Staff lift heavy boxes")]), Usage()
            found = [finding()] if system == REVIEW_SYSTEM else []
            return DraftAssessment(findings=found, missing_information=[]), Usage()

    result = analyse([DOC], ForgetfulLLM())
    assert [f.risk_fact_ids for f in result.findings] == [["F1"]]
    assert result.unused_workforce_fact_ids == []


def test_exposure_inferred_from_a_control_is_marked():
    control = draft("Staff lift heavy boxes", kind="control").model_dump()
    facts = {"F1": Fact(id="F1", doc_id="D1", **control)}
    checked = check_finding(finding(risk_fact_ids=["F1"]), facts, 1)
    assert (checked.risk_fact_ids, checked.control_fact_ids) == ([], ["F1"])
    assert checked.warnings == [INFERRED]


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
    assert result.usage.calls == len(llm.prompts) == 4  # the last is the workforce review


def test_sample_rejects_the_invented_quote(fennbridge):
    result = analyse(fennbridge, StubLLM())
    assert len(result.facts) == 12
    assert [r.fact.statement for r in result.rejected_facts] == ["The factory flooded last year."]
    assert not any(f.warnings for f in result.findings)


def test_scorer_reports_misses_and_leaks(fennbridge):
    gold = json.loads((HERE / "gold.json").read_text())["fennbridge"]
    result = analyse(fennbridge, StubLLM())
    result.missing_information.append("Janet Example")
    row = score(gold, fennbridge, result)
    assert row["leaks"] == ["janet example"]
    assert row["missed_findings"] == ["repetitive lifting", "system outage", "customer default"]
    assert row["status_accuracy"] == 1.0


def test_gold_evidence_exists_in_the_documents():
    gold = json.loads((HERE / "gold.json").read_text())
    for name, target in gold.items():
        docs = {d.name: d for d in load_case(name)}
        for doc, page, text in target["facts"] + [f["evidence"] for f in target["findings"]]:
            assert normalise(text) in normalise(docs[doc].page(page).text), (doc, page, text)


def test_a_hyphen_at_a_line_end_may_belong_to_the_word():
    page = Page(number=1, text="Work at high-\nrisk sites with 5-\n10 agency staff.")
    doc = Document(id="D1", name="a.pdf", pages=[page])
    assert check_fact(draft("high-risk sites with 5-10 agency"), doc) is None
    assert check_fact(draft("high-risk sites with 510 agency"), doc) is not None


def test_non_pdf_is_refused():
    with pytest.raises(DocumentError, match="not a PDF"):
        read_pdf(b"hello", "x.pdf", "D1")


def test_any_failure_inside_the_pdf_library_is_a_readable_error(monkeypatch):
    def broken(_):
        raise NotImplementedError("unknown filter")

    monkeypatch.setattr(pdf, "PdfReader", broken)
    with pytest.raises(DocumentError) as error:
        read_pdf(b"%PDF-1.7", "x.pdf", "D1")
    assert error.value.payload()["code"] == "pdf_unreadable"


def test_half_characters_are_replaced():
    assert pdf.clean("a\ud800b") == "a?b"


@pytest.mark.parametrize(
    ("kind", "status", "code"),
    [
        ("AuthenticationError", 401, "key_rejected"),
        ("RateLimitError", 429, "rate_limited"),
        ("InternalServerError", 500, "provider_status"),
    ],
)
@pytest.mark.parametrize("sdk", [openai, anthropic])
def test_provider_errors_are_safe_to_show(sdk, kind, status, code):
    response = httpx.Response(status, request=httpx.Request("POST", "https://example.com"))
    with pytest.raises(ModelError) as error, provider_errors(sdk, "Provider"):
        raise getattr(sdk, kind)("internal detail", response=response, body=None)
    assert error.value.code == code
    assert "internal detail" not in str(error.value)


def test_avalai_retries_output_that_breaks_the_schema(monkeypatch):
    monkeypatch.setenv("AVALAI_API_KEY", "test")
    llm = AvalAILLM()
    answers = ["{}", '{"facts": []}']

    def create(**request):
        assert request["response_format"]["json_schema"]["schema"]["additionalProperties"] is False
        return SimpleNamespace(
            usage=SimpleNamespace(prompt_tokens=10, completion_tokens=5),
            choices=[
                SimpleNamespace(
                    finish_reason="stop", message=SimpleNamespace(content=answers.pop(0))
                )
            ],
        )

    completions = SimpleNamespace(create=create)
    llm.client = SimpleNamespace(chat=SimpleNamespace(completions=completions))
    result, usage = llm.structured("system", "prompt", DraftFacts)
    assert result.facts == []
    assert (usage.calls, usage.input_tokens) == (2, 20)


def test_long_documents_are_split_without_losing_pages():
    pages = [Page(number=n, text="x" * 15_000) for n in range(1, 8)]
    parts = split(Document(id="D1", name="long.pdf", pages=pages))
    assert len(parts) == 4
    assert [p.number for part in parts for p in part] == list(range(1, 8))
