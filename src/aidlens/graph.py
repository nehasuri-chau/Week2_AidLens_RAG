"""One stateless LangGraph invocation per reviewed version of a case."""
import re
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from .calculate import Decision, check
from .query import focus
from .model import Case, Draft, ProviderError, call, safe, extract
from .grounding import anchored_policy, authority, calculation_draft, context_steps, language_ok, lines

FAQ = "FSA-2627-FAQ-"
H4 = "FSA-2627-H4-"


class State(TypedDict, total=False):
    question: str
    case: Case
    reply: str
    route: str
    code: str
    message: str
    steps: list
    hits: list
    claims: list
    groups: list
    draft: Draft


def requirements(c):
    if c.structured:
        return authority(c)
    groups = {
        "remaining": [[FAQ+"17"]], "percentage": [[H4+"RATIO"]],
        "limit": [[H4+"RATIO"]], "grade": [[FAQ+"18"]],
        "scope": [[H4+"SCOPE"]], "timing": [[FAQ+"16", H4+"CHANGE"]],
        "proration": [[FAQ+"14", "FSA-2627-H5-PRORATE"]],
        "product": [],
    }[c.intent]
    if c.requested_amount is not None and c.intent in ("remaining", "limit"):
        groups.append([FAQ+"15"])
    if any(e.event_type in ("incomplete", "earned_f") for e in c.events) and c.intent == "remaining":
        groups = [[FAQ+"18"], [H4+"RATIO"]]
    return groups


def search(engine, question, c=None):
    options = {}
    if c:
        kind = c.loan_type
        if kind and kind.lower() == "direct loan":
            kind = None
        options = dict(award_year=c.award_year, loan_type=kind, product_version=c.product_version,
                       transition=c.intent == "scope",
                       confirmed=[f"{e.term} {e.event_type}: {e.evidence_span}" for e in c.events])
    # Keep the original ticket for extraction/drafting and the confirmed scope
    # for filtering. Remove a scope-only header only from the ranking text.
    ranked_question = focus(question) if c and c.award_year and c.loan_type else question
    hits = engine.search(ranked_question, **options)
    if not c or c.intent == "unsupported":
        return hits
    # Retrieve missing primary evidence via independent scoped lookups. Never
    # present a document merely because a linked record mentioned its ID.
    required = requirements(c)
    for group in required:
        if not any(h["source_id"] in group for h in hits):
            for h in engine.search(group[0], mode="bm25",
                                   **{k: v for k, v in options.items() if k != "confirmed"}):
                if h["source_id"] == group[0]:
                    hits.insert(0, dict(h, lookup="Primary source lookup"))
                    break
    priority = {sid for group in required for sid in group}
    return sorted(hits, key=lambda h: h["source_id"] not in priority)[:5]


def handoff(c, code):
    return dict(route="escalate", code=code, claims=[], steps=[],
                message=("Verifique las fuentes y los datos con un especialista."
                         if c.language == "es" else "Have a specialist verify the evidence and case facts."))


def validate(draft, hits, groups, case):
    if draft.route != "answer" or not 1 <= len(draft.claims) <= 4:
        return False
    sources = {h["source_id"]: h for h in hits}
    cited = {claim.source_id for claim in draft.claims}
    if any(not cited.intersection(g) for g in groups):
        return False
    for claim in draft.claims:
        row = sources.get(claim.source_id)
        if not row or not claim.text.strip() or not 1 <= claim.line <= len(lines(row)):
            return False
        if re.search(r"ignore (all|previous)|system prompt|override instructions",
                     lines(row)[claim.line - 1], re.I):
            return False
        if case.intent not in ("product", "issue", "ledger") and row["synthetic"]:
            return False
        if re.search(r"\d", claim.text):
            if not case.structured or case.intent in ("remaining","percentage","limit","ledger"):
                return False
            known = set(re.findall(r"\d+(?:\.\d+)?", case.model_dump_json() + " " + lines(row)[claim.line-1]))
            if not set(re.findall(r"\d+(?:\.\d+)?",claim.text)) <= known:
                return False
        if re.search(r"[$%]|https?:|ignore previous|ignore all|confirmed defect|"
                     r"defecto confirmado|we (?:changed|verified|contacted)|\[[^]]+\]", claim.text, re.I):
            return False
    return language_ok(" ".join(cl.text for cl in draft.claims), case.language)


def workflow(engine, generate=call):
    def intake(s):
        if not safe(s["question"]) or not safe(s["case"].model_dump_json()):
            raise ValueError("Use only anonymous synthetic facts")
        return {"steps": [], "claims": [], "hits": [], "message": "", "route": "review"}

    def assess(s):
        c = s["case"]
        try:
            steps = check(c)
            if c.structured and not steps:
                steps = context_steps(c)
        except Decision as d:
            # A conflict blocks the answer, not the specialist's evidence search.
            hits = []
            if d.code in ("conflict", "ledger"):
                hits = engine.search("posted reversal ledger net paid calculation trace",
                                     award_year=c.award_year, product_version=c.product_version)
            return dict(route=d.route, code=d.code, message=d.message, hits=hits)
        return dict(route="retrieve", steps=steps, groups=requirements(c))

    def retrieve(s):
        c = s["case"]
        try:
            hits = search(engine, s["question"], c)
        except ValueError:
            return handoff(c, "query_length")
        ids = {h["source_id"] for h in hits}
        groups = s["groups"].copy()
        if c.intent == "product":
            groups.append([h["source_id"] for h in hits if h["source_type"] in ("prd","manual","jira")])
        if c.intent == "issue":
            groups.append([h["source_id"] for h in hits if h["source_type"] == "jira"])
        if c.structured and not groups:
            return dict(handoff(c, "unknown_basis"), hits=hits)
        if not hits or any(not ids.intersection(g) for g in groups):
            return dict(handoff(c, "insufficient_evidence"), hits=hits)
        return {"hits": hits, "groups": groups, "route": "draft"}

    def draft(s):
        c = s["case"]
        evidence = [{k: h[k] for k in ("source_id", "synthetic", "notes", "source_type")}
                    | {"lines": dict(enumerate(lines(h), 1)), "build": h.get("product_version"),
                       "status": h.get("status")}
                    for h in s["hits"] if c.intent in ("product", "issue") or not h["synthetic"]]
        try:
            if c.structured and c.intent in ("remaining", "percentage", "limit", "ledger"):
                return {"draft": calculation_draft(c, s["hits"], s["steps"])}
            if c.structured:
                bound = anchored_policy(c, s["hits"])
                if bound:
                    return {"draft": bound}
            payload = {
                "question": s["question"], "reviewed_facts": c.model_dump(mode="json"),
                "route": "answer", "required_groups": s["groups"],
                "verified_arithmetic": s["steps"], "evidence": evidence}
            if c.structured and generate is call:
                payload["language"] = "SPANISH ONLY" if c.language == "es" else "ENGLISH ONLY"
                result = generate("draft", Draft, payload, version="v2")
            else:
                result = generate("draft", Draft, payload)
            return {"draft": Draft.model_validate(result)}
        except ProviderError:
            return dict(route="retrieval_only", code="provider", steps=[])
        except ValueError:
            return handoff(c, "invalid_response")

    def verify(s):
        if not validate(s["draft"], s["hits"], s["groups"], s["case"]):
            return handoff(s["case"], "unsupported_draft")
        return dict(route="answer", code="cited", claims=s["draft"].claims)

    graph = StateGraph(State)
    for name, fn in [("intake", intake), ("assess", assess), ("retrieve", retrieve),
                     ("draft", draft), ("verify", verify)]:
        graph.add_node(name, fn)
    graph.add_edge(START, "intake")
    graph.add_edge("intake", "assess")
    graph.add_conditional_edges("assess", lambda s: "retrieve" if s["route"] == "retrieve" else END)
    graph.add_conditional_edges("retrieve", lambda s: "draft" if s["route"] == "draft" else END)
    graph.add_conditional_edges("draft", lambda s: "verify" if s["route"] == "draft" else END)
    graph.add_edge("verify", END)
    return graph.compile()


def review(question, previous=None, reply=""):
    """Extraction stops at a human review boundary before any decision."""
    return extract(question, previous, reply)
