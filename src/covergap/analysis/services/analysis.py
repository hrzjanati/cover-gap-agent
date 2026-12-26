"""LangGraph workflow: extract, check evidence, repair once, assess, check findings."""

import json
from concurrent.futures import ThreadPoolExecutor
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from covergap.analysis.models.schemas import (
    Analysis,
    Document,
    DraftAssessment,
    DraftFact,
    DraftFacts,
    Fact,
    Finding,
    Page,
    RejectedFact,
    Usage,
)
from covergap.analysis.services import prompts
from covergap.analysis.services.evidence import check_fact, check_finding, rank, unused_workforce
from covergap.analysis.services.ports import LLM, ReadDocument
from covergap.analysis.services.progress import Progress

PART_CHARS = 40_000  # long reports are read in parts, so details in the middle are not skipped
WORKERS = 8


def read_documents(files: list[tuple[str, bytes]], read: ReadDocument) -> list[Document]:
    return [read(data, name, f"D{number}") for number, (name, data) in enumerate(files, 1)]


def split(doc: Document) -> list[list[Page]]:
    parts: list[list[Page]] = [[]]
    size = 0
    for page in doc.pages:
        if parts[-1] and size + len(page.text) > PART_CHARS:
            parts.append([])
            size = 0
        parts[-1].append(page)
        size += len(page.text)
    return parts


class State(TypedDict, total=False):
    documents: list[Document]
    drafts: list[tuple[str, DraftFact]]
    facts: list[Fact]
    rejected: list[RejectedFact]
    repaired: bool
    assessment: DraftAssessment
    findings: list[Finding]
    dropped: list[str]
    usage: Usage


def build_graph(llm: LLM, progress: Progress):
    def read(jobs: list[tuple[str, str]]) -> tuple[list[tuple[str, DraftFact]], Usage]:
        """Run extraction prompts in parallel, keeping document order."""

        def work(job: tuple[str, str]) -> tuple[DraftFacts, Usage]:
            result = llm.structured(prompts.EXTRACT_SYSTEM, job[1], DraftFacts)
            progress.step()
            return result

        drafts, usage = [], Usage()
        with ThreadPoolExecutor(WORKERS) as pool:
            results = pool.map(work, jobs)
            for (doc_id, _), (result, used) in zip(jobs, results, strict=True):
                drafts += [(doc_id, fact) for fact in result.facts]
                usage = usage.add(used)
        return drafts, usage

    def extract(state: State) -> State:
        jobs = [
            (doc.id, prompts.extract_prompt(doc.name, [(p.number, p.text) for p in part]))
            for doc in state["documents"]
            for part in split(doc)
        ]
        progress.enter("reading", len(jobs))
        drafts, usage = read(jobs)
        return {"drafts": drafts, "facts": [], "rejected": [], "repaired": False, "usage": usage}

    def verify(state: State) -> State:
        docs = {d.id: d for d in state["documents"]}
        facts, rejected = list(state["facts"]), list(state["rejected"])
        seen = {(f.doc_id, f.page, f.quote, f.kind) for f in facts}
        for doc_id, draft in state["drafts"]:
            problem = check_fact(draft, docs[doc_id])
            if problem:  # kept for the audit trail even if the repair round fixes it
                rejected.append(RejectedFact(doc_id=doc_id, fact=draft, reason=problem))
                continue
            key = (doc_id, draft.page, draft.quote, draft.kind)
            if key not in seen:
                seen.add(key)
                facts.append(Fact(id=f"F{len(facts) + 1}", doc_id=doc_id, **draft.model_dump()))
        return {"facts": facts, "rejected": rejected}

    def repair(state: State) -> State:
        jobs = []
        for doc in state["documents"]:
            failed = [r for r in state["rejected"] if r.doc_id == doc.id]
            if not failed:
                continue
            near = {n for r in failed for n in range(r.fact.page - 1, r.fact.page + 2)}
            pages = [(p.number, p.text) for p in doc.pages if p.number in near]
            problems = [f"{r.fact.model_dump_json()} ({r.reason})" for r in failed]
            base = prompts.extract_prompt(doc.name, pages)
            jobs.append((doc.id, prompts.repair_prompt(base, problems)))
        progress.enter("repairing", len(jobs))
        drafts, usage = read(jobs)
        return {"drafts": drafts, "repaired": True, "usage": state["usage"].add(usage)}

    def assess(state: State) -> State:
        if not state["facts"]:
            empty = DraftAssessment(
                findings=[], missing_information=["No verifiable facts were found."]
            )
            return {"assessment": empty}
        names = {d.id: d.name for d in state["documents"]}
        payload = [
            {**f.model_dump(exclude={"doc_id"}), "document": names[f.doc_id]}
            for f in state["facts"]
        ]
        prompt = prompts.assess_prompt(json.dumps(payload, indent=1))
        progress.enter("assessing")
        result, used = llm.structured(prompts.ASSESS_SYSTEM, prompt, DraftAssessment)
        return {"assessment": result, "usage": state["usage"].add(used)}

    def review(state: State) -> State:
        """Second look at workforce facts that no finding cites, so no job group is lost."""
        assessment = state["assessment"]
        unused = unused_workforce(assessment.findings, state["facts"])
        if not unused:
            return {}
        progress.enter("reviewing")
        # Only workforce and policy facts matter here.
        facts = [f for f in state["facts"] if f.module == "workforce" or f.kind == "existing_cover"]
        payload = json.dumps([f.model_dump(exclude={"doc_id"}) for f in facts], indent=1)
        titles = [f.title for f in assessment.findings]
        prompt = prompts.review_prompt(payload, titles, unused)
        extra, used = llm.structured(prompts.REVIEW_SYSTEM, prompt, DraftAssessment)
        merged = DraftAssessment(
            findings=assessment.findings + extra.findings,
            missing_information=assessment.missing_information,
        )
        return {"assessment": merged, "usage": state["usage"].add(used)}

    def validate(state: State) -> State:
        by_id = {f.id: f for f in state["facts"]}
        findings, dropped = [], []
        for draft in state["assessment"].findings:
            result = check_finding(draft, by_id, len(findings) + 1)
            (dropped if isinstance(result, str) else findings).append(result)
        findings.sort(key=rank)
        for number, finding in enumerate(findings, 1):
            finding.id = f"R{number}"
        return {"findings": findings, "dropped": dropped}

    def after_verify(state: State) -> str:
        return "repair" if state["rejected"] and not state["repaired"] else "assess"

    graph = StateGraph(State)
    for node in (extract, verify, repair, assess, review, validate):
        graph.add_node(node.__name__, node)
    graph.add_edge(START, "extract")
    graph.add_edge("extract", "verify")
    graph.add_conditional_edges("verify", after_verify, ["repair", "assess"])
    graph.add_edge("repair", "verify")
    graph.add_edge("assess", "review")
    graph.add_edge("review", "validate")
    graph.add_edge("validate", END)
    return graph.compile()


def analyse(documents: list[Document], llm: LLM, progress: Progress | None = None) -> Analysis:
    state = build_graph(llm, progress or Progress(WORKERS)).invoke({"documents": documents})
    return Analysis(
        facts=state["facts"],
        rejected_facts=state["rejected"],
        findings=state["findings"],
        dropped_findings=state["dropped"],
        unused_workforce_fact_ids=unused_workforce(state["findings"], state["facts"]),
        missing_information=state["assessment"].missing_information,
        usage=state["usage"],
        engine=llm.name,
    )
