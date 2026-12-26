"""Scores the agent on the synthetic cases. Calls the configured model and costs money.

uv run python evals/run.py --runs 3
"""

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

from dotenv import load_dotenv

from covergap.analysis.infrastructure.llm import default_llm
from covergap.analysis.infrastructure.pdf import read_pdf
from covergap.analysis.models.schemas import Analysis, Document
from covergap.analysis.services.analysis import analyse, read_documents
from covergap.analysis.services.evidence import normalise

HERE = Path(__file__).parent


def load_case(name: str) -> list[Document]:
    paths = sorted((HERE / "cases" / name).glob("*.pdf"))
    return read_documents([(p.name, p.read_bytes()) for p in paths], read_pdf)


def ratio(hits: int, total: int) -> float | None:
    return round(hits / total, 3) if total else None


def score(gold: dict, documents: list[Document], result: Analysis) -> dict:
    names = {d.id: d.name for d in documents}
    facts = {f.id: f for f in result.facts}

    def matches(fact, target) -> bool:
        doc, page, text = target
        return (names[fact.doc_id], fact.page) == (doc, page) and normalise(text) in normalise(
            fact.quote
        )

    missed_facts = [t for t in gold["facts"] if not any(matches(f, t) for f in facts.values())]
    missed, wrong_status = [], []
    for want in gold["findings"]:
        found = [
            f
            for f in result.findings
            if f.cover in want["cover"]
            and any(matches(facts[i], want["evidence"]) for i in f.risk_fact_ids)
        ]
        if not found:
            missed.append(want["name"])
        elif not any(f.cover_status in want["status"] for f in found):
            wrong_status.append(want["name"])

    found_count = len(gold["findings"]) - len(missed)
    output = " ".join(
        [f.model_dump_json() for f in result.facts]
        + [f.model_dump_json() for f in result.findings]
        + result.missing_information
    ).lower()
    # Every rejected quote counts against the model, including ones the repair round fixed.
    quotes = len(result.facts) + len(result.rejected_facts)
    return {
        "first_pass_quote_validity": ratio(len(result.facts), quotes),
        "fact_recall": ratio(len(gold["facts"]) - len(missed_facts), len(gold["facts"])),
        "finding_recall": ratio(found_count, len(gold["findings"])),
        "status_accuracy": ratio(found_count - len(wrong_status), found_count),
        "findings_returned": len(result.findings),
        "leaks": [t for t in gold["forbidden"] if t in output],
        "missed_facts": missed_facts,
        "missed_findings": missed,
        "wrong_status": wrong_status,
        "usage": result.usage.model_dump(),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=1)
    args = parser.parse_args()
    gold = json.loads((HERE / "gold.json").read_text())
    load_dotenv()
    llm = default_llm()

    def evaluate(job: tuple[int, str]) -> dict:
        run, name = job
        documents = load_case(name)
        result = analyse(documents, llm)
        row = {"case": name, "run": run, **score(gold[name], documents, result)}
        print(json.dumps(row, indent=2, ensure_ascii=False))
        return {**row, "analysis": result.model_dump(mode="json")}

    jobs = [(run, name) for run in range(1, args.runs + 1) for name in gold]
    with ThreadPoolExecutor(6) as pool:
        rows = list(pool.map(evaluate, jobs))
    out = HERE / "results" / f"{datetime.now(UTC):%Y%m%d-%H%M%S}.json"
    out.parent.mkdir(exist_ok=True)
    meta = {"model": llm.name, "rows": rows}
    out.write_text(json.dumps(meta, indent=2, ensure_ascii=False))
    print(f"Saved {out}")


if __name__ == "__main__":
    main()
