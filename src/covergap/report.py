"""Markdown report. Only findings a broker accepted are included."""

from .schemas import Decision, Module
from .store import Case


def _label(value: str) -> str:
    return value.replace("_", " ").capitalize()


def render(case: Case) -> str:
    facts = {f.id: f for f in case.analysis.facts}
    names = {d.id: d.name for d in case.documents}
    lines = [
        f"# Cover review: {case.company}",
        "",
        (
            f"Approved by a broker on {case.approved_at:%d %B %Y}. "
            f"Drafted with: {case.analysis.engine}."
        ),
        "",
        "Possible gaps for discussion. This is not a quote or a statement of cover.",
        "",
    ]
    for module, heading in (
        (Module.WORKFORCE, "Workforce and HSE"),
        (Module.OPERATIONS, "Assets and operations"),
    ):
        chosen = [
            f
            for f in case.analysis.findings
            if f.module is module and f.decision is Decision.ACCEPTED
        ]
        if not chosen:
            continue
        lines += [f"## {heading}", ""]
        for finding in chosen:
            lines += [
                f"### {finding.title}",
                "",
                (
                    f"- Cover to review: {_label(finding.cover)} "
                    f"({_label(finding.cover_status).lower()})"
                ),
                f"- Severity: {finding.severity}. Likelihood: {finding.likelihood}.",
            ]
            if finding.job_group:
                lines.append(f"- Job group: {finding.job_group}")
            lines += [f"- Possible loss: {finding.potential_loss}", f"- Why: {finding.rationale}"]
            if finding.question:
                lines.append(f"- Ask the client: {finding.question}")
            if finding.broker_note:
                lines.append(f"- Broker note: {finding.broker_note}")
            lines += ["", "Evidence:", ""]
            for fid in finding.risk_fact_ids + finding.control_fact_ids + finding.cover_fact_ids:
                fact = facts[fid]
                lines.append(f'- "{fact.quote}" ({names[fact.doc_id]}, page {fact.page})')
            lines.append("")
    if case.analysis.missing_information:
        lines += ["## Missing information", ""]
        lines += [f"- {item}" for item in case.analysis.missing_information] + [""]
    return "\n".join(lines)
