"""LangGraph workflow: extract, check evidence, repair once, assess, check findings."""

import json
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from . import prompts
from .evidence import check_fact, check_finding
from .llm import LLM
from .schemas import (
    Analysis,
    Document,
    DraftAssessment,
    DraftFact,
    DraftFacts,
    Fact,
    Finding,
    RejectedFact,
    Usage,
)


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


def build_graph(llm: LLM):
    def base_prompt(doc: Document) -> str:
        return prompts.extract_prompt(doc.name, [(p.number, p.text) for p in doc.pages])

    def extract(state: State) -> State:
        drafts, usage = [], Usage()
        for doc in state["documents"]:
            result, used = llm.structured(prompts.EXTRACT_SYSTEM, base_prompt(doc), DraftFacts)
            drafts += [(doc.id, fact) for fact in result.facts]
            usage = usage.add(used)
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
        drafts, usage = [], state["usage"]
        for doc in state["documents"]:
            problems = [
                f"{r.fact.model_dump_json()} ({r.reason})"
                for r in state["rejected"]
                if r.doc_id == doc.id
            ]
            if problems:
                prompt = prompts.repair_prompt(base_prompt(doc), problems)
                result, used = llm.structured(prompts.EXTRACT_SYSTEM, prompt, DraftFacts)
                drafts += [(doc.id, fact) for fact in result.facts]
                usage = usage.add(used)
        return {"drafts": drafts, "repaired": True, "usage": usage}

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
        result, used = llm.structured(prompts.ASSESS_SYSTEM, prompt, DraftAssessment)
        return {"assessment": result, "usage": state["usage"].add(used)}

    def validate(state: State) -> State:
        by_id = {f.id: f for f in state["facts"]}
        findings, dropped = [], []
        for draft in state["assessment"].findings:
            result = check_finding(draft, by_id, len(findings) + 1)
            (dropped if isinstance(result, str) else findings).append(result)
        return {"findings": findings, "dropped": dropped}

    def after_verify(state: State) -> str:
        return "repair" if state["rejected"] and not state["repaired"] else "assess"

    graph = StateGraph(State)
    for node in (extract, verify, repair, assess, validate):
        graph.add_node(node.__name__, node)
    graph.add_edge(START, "extract")
    graph.add_edge("extract", "verify")
    graph.add_conditional_edges("verify", after_verify, ["repair", "assess"])
    graph.add_edge("repair", "verify")
    graph.add_edge("assess", "validate")
    graph.add_edge("validate", END)
    return graph.compile()


def analyse(documents: list[Document], llm: LLM) -> Analysis:
    state = build_graph(llm).invoke({"documents": documents})
    return Analysis(
        facts=state["facts"],
        rejected_facts=state["rejected"],
        findings=state["findings"],
        dropped_findings=state["dropped"],
        missing_information=state["assessment"].missing_information,
        usage=state["usage"],
        engine=llm.name,
    )
