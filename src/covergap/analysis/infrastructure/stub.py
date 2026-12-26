"""Hand-written answers for the synthetic Fennbridge case.

This is NOT model output. It lets people open the interface and lets tests run without an API key.
One quote is wrong on purpose, to show the evidence check rejecting it.
"""

from covergap.analysis.models.schemas import DraftAssessment, DraftFacts, Usage
from covergap.analysis.services.prompts import EXTRACT_SYSTEM

W, O = "workforce", "operations"


def _fact(module, kind, statement, page, quote, job_group=None, covers=()):
    return {
        "module": module,
        "kind": kind,
        "statement": statement,
        "page": page,
        "quote": quote,
        "job_group": job_group,
        "covers": list(covers),
    }


FACTS = {
    "annual-report.pdf": [
        _fact(
            O,
            "asset",
            "Peak chilled stock is worth £3.1m.",
            2,
            "Peak chilled stock is valued at £3.1m.",
        ),
        _fact(
            O,
            "incident",
            "A refrigeration failure destroyed 38 pallets.",
            2,
            "a refrigeration failure led to the disposal of 38 pallets of finished goods",
        ),
        _fact(
            O,
            "asset",
            "Both cooking lines rely on one boiler.",
            2,
            "Both cooking lines depend on one steam boiler, and there is no standby unit.",
        ),
        _fact(
            O,
            "hazard",
            "The factory flooded last year.",
            2,
            "The factory was flooded in the previous year.",
        ),
    ],
    "hse-report.pdf": [
        _fact(
            W,
            "hazard",
            "Pedestrians and reversing forklifts share the loading bay.",
            1,
            "Warehouse operatives share the loading bay with reversing forklift trucks.",
            "Warehouse operatives",
        ),
        _fact(
            W,
            "incident",
            "Four forklift near misses were recorded.",
            1,
            "Four near misses between forklifts and pedestrians were recorded in the year.",
            "Warehouse operatives",
        ),
        _fact(
            W,
            "control",
            "Forklift drivers are licensed and get refresher training.",
            1,
            "Forklift drivers hold current licences",
            "Forklift drivers",
        ),
        _fact(
            W,
            "hazard",
            "Tray-wash noise is 88 dB(A) over a working day.",
            2,
            "Noise in the tray-wash area was measured at 88 dB(A) over a working day.",
            "Tray-wash staff",
        ),
        _fact(
            W,
            "control",
            "Hearing protection is supplied but not always worn.",
            2,
            "Hearing protection is supplied, but checks found it was worn by six of ten staff.",
            "Tray-wash staff",
        ),
        _fact(
            W,
            "activity",
            "A quarter of the night shift is agency labour.",
            3,
            "Agency workers make up a quarter of the night shift",
            "Agency workers",
        ),
    ],
    "insurance-schedule.pdf": [
        _fact(
            W,
            "existing_cover",
            "Employers' liability limit is £10m.",
            1,
            "Employers' liability: limit of indemnity £10m any one occurrence.",
            covers=["employers_liability"],
        ),
        _fact(
            W,
            "existing_cover",
            "Undeclared agency labour is excluded.",
            1,
            "No agency labour has been declared.",
            covers=["employers_liability"],
        ),
        _fact(
            O,
            "existing_cover",
            "Stock deterioration is excluded from property damage.",
            1,
            "Property damage excludes deterioration of stock following a change in temperature.",
            covers=["property"],
        ),
    ],
}


def _finding(
    title,
    module,
    group,
    loss,
    severity,
    likelihood,
    cover,
    status,
    why,
    risks,
    controls,
    covers,
    question,
):
    return {
        "title": title,
        "module": module,
        "job_group": group,
        "potential_loss": loss,
        "severity": severity,
        "likelihood": likelihood,
        "cover": cover,
        "cover_status": status,
        "rationale": why,
        "risk_fact_ids": risks,
        "control_fact_ids": controls,
        "cover_fact_ids": covers,
        "question": question,
    }


ASSESSMENT = {
    "findings": [
        _finding(
            "Agency night-shift workers may fall outside employers' liability",
            W,
            "Agency workers",
            "Injury claims from agency workers.",
            "high",
            "medium",
            "employers_liability",
            "unclear",
            "The policy excludes undeclared agency labour, and none has been declared.",
            ["F9"],
            [],
            ["F10", "F11"],
            "How many agency workers are used, and has the insurer been told?",
        ),
        _finding(
            "Forklift strike in the shared loading bay",
            W,
            "Warehouse operatives",
            "Serious injury to a pedestrian.",
            "high",
            "medium",
            "employers_liability",
            "evidenced",
            "Near misses were recorded where people and trucks share a route.",
            ["F4", "F5"],
            ["F6"],
            ["F10"],
            "Is there a plan to separate the pedestrian route?",
        ),
        _finding(
            "Long-term hearing damage in the tray-wash area",
            W,
            "Tray-wash staff",
            "Hearing loss claims that emerge years later.",
            "medium",
            "medium",
            "employers_liability",
            "evidenced",
            "Measured noise is high and protection is worn inconsistently.",
            ["F7"],
            ["F8"],
            ["F10"],
            "Are hearing checks offered to this job group?",
        ),
        _finding(
            "Chilled stock loss after a refrigeration failure",
            O,
            None,
            "Loss of up to £3.1m of chilled stock.",
            "high",
            "medium",
            "stock_deterioration",
            "not_evidenced",
            "It has happened once, and the property policy excludes it.",
            ["F1", "F2"],
            [],
            ["F12"],
            "Is there a separate deterioration of stock policy?",
        ),
        _finding(
            "Production stop if the only boiler fails",
            O,
            None,
            "Lost production on both cooking lines.",
            "high",
            "unknown",
            "business_interruption",
            "not_evidenced",
            "Both lines rely on one boiler, and no interruption cover was seen.",
            ["F3"],
            [],
            [],
            "How long would a replacement boiler take to arrive?",
        ),
    ],
    "missing_information": ["Claims history was not provided.", "Boiler inspection records."],
}


class StubLLM:
    name = "stub (hand-written sample, not model output)"

    def structured(self, system, prompt, schema):
        if system != EXTRACT_SYSTEM:
            return DraftAssessment.model_validate(ASSESSMENT), Usage()
        facts = (
            []
            if "An earlier attempt" in prompt
            else next((v for name, v in FACTS.items() if f"name='{name}'" in prompt), [])
        )
        return DraftFacts.model_validate({"facts": facts}), Usage()
