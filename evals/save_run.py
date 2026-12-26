"""Analyses one public PDF and saves the run with only the quotes that its findings cite.

uv run python evals/save_run.py report.pdf https://example.com/report.pdf "Company plc" out.json
"""

import sys
import time
from pathlib import Path

from dotenv import load_dotenv

from covergap.analysis.infrastructure.llm import default_llm
from covergap.analysis.infrastructure.pdf import read_pdf
from covergap.analysis.models.schemas import Analysis
from covergap.analysis.services.analysis import analyse
from covergap.cases.models.case import Case


def cited_only(analysis: Analysis) -> Analysis:
    """The report is someone else's work, so keep no more of it than the findings need."""
    cited = set(analysis.unused_workforce_fact_ids) | {
        fact_id
        for finding in analysis.findings
        for fact_id in finding.risk_fact_ids + finding.control_fact_ids + finding.cover_fact_ids
    }
    return analysis.model_copy(update={"facts": [f for f in analysis.facts if f.id in cited]})


def main() -> None:
    pdf, url, company, out = sys.argv[1:]
    load_dotenv()
    document = read_pdf(Path(pdf).read_bytes(), url.rsplit("/", 1)[-1], "D1")
    start = time.monotonic()
    analysis = analyse([document], default_llm())
    slim = document.model_copy(update={"pages": [], "source_url": url})
    case = Case(company=company, documents=[slim], analysis=cited_only(analysis))
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(case.model_dump_json(indent=1))
    print(f"{len(document.pages)} pages, {time.monotonic() - start:.0f} s, {analysis.usage}")
    print(f"{len(analysis.facts)} facts, {len(analysis.rejected_facts)} rejected quotes")
    print(f"{len(analysis.findings)} findings, dropped: {analysis.dropped_findings}")


if __name__ == "__main__":
    main()
