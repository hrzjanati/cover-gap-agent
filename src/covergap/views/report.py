"""Markdown report. Only findings a broker accepted are included."""

from ..models.case import Case
from ..models.schemas import Decision, Module


def _label(value: str) -> str:
    return value.replace("_", " ").capitalize()


STATUS = {"not_evidenced": "not found in the documents"}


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
    lines += ["## Risk index", "", "| Area | Index | Level |", "| --- | --- | --- |"]
    for g in [case.risk.overall, *case.risk.areas]:
        index = "-" if g.index is None else f"{g.index}/100"
        lines.append(f"| {g.name.capitalize()} | {index} | {g.caution.capitalize()} |")
    lines += [
        "",
        (
            "Severity times likelihood for the three worst findings in each area. It ranks what to "
            "look at first. It is not the probability of an accident or a claim."
        ),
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
                    f"({STATUS.get(finding.cover_status, finding.cover_status)})"
                ),
                f"- Severity: {finding.severity}. Likelihood: {finding.likelihood}.",
            ]
            if finding.job_group:
                lines.append(f"- Job group: {finding.job_group}")
            lines += [f"- Possible loss: {finding.potential_loss}", f"- Why: {finding.rationale}"]
            if finding.broker_angle:
                lines.append(f"- Why raise it: {finding.broker_angle}")
            if finding.note:
                lines.append(f"- Note: {finding.note}")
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
