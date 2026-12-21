"""Sparse, typed observations for a case; normalize before human review."""
import re
from typing import Literal

from .model import Case, Event, Record, guard_adjustment
from .reconcile import reconcile


class Observation(Record):
    field: Literal[
        "fall_initial", "fall_at_payment", "fall_current", "spring_initial", "spring_current",
        "spring_estimate", "full_time_year", "credits", "earned", "grade", "attended",
        "withdrawal", "dropped_after_payment", "dropped_before_check", "days_before_grade_import",
        "annual_max", "request", "revised_cap", "standard_prorated_cap", "paid", "adjusted",
        "posted_reversal", "pending_reversal", "ledger_net", "trace_paid", "same_cutoff",
        "loan_start", "payment_date", "bbay_start", "academic_year", "loan_terms",
        "program_years", "terms_remaining", "final_period", "standard_proration",
        "proposed_percent", "batch_percent", "interactive_percent", "reported_result",
        "program", "live_access_requested", "correction_requested"]
    value: str
    evidence: str


class Profile(Record):
    observations: list[Observation]


class Intake(Record):
    language: Literal["en", "es"]
    goal: Literal["percentage", "credits", "timing", "grade", "remaining", "limit",
                  "ledger", "scope", "proration", "issue", "product", "unsupported"]
    loan_type: Literal["Direct Subsidized", "Direct Unsubsidized", "Direct Loan", "Parent PLUS"] | None
    award_year: str | None
    calendar: Literal["semester", "other"] | None
    loan_period: Literal["fall-spring", "fall", "spring", "other"] | None
    product_version: str | None
    conflicts: list[str]
    files: list[Profile]


def profile(file, data, question):
    facts, spans = {}, {}
    conflicts = data.conflicts.copy()
    for obs in file.observations:
        key = obs.field
        value = obs.value.strip()
        if key in facts and facts[key] != value:
            conflicts.append(f"{key}: {facts[key]} / {value}")
        facts[key], spans[key] = value, obs.evidence

    def integer(key):
        value = facts.get(key, "")
        return int(value) if re.fullmatch(r"\d{1,3}", value) else None

    def boolean(key):
        return {"true": True, "false": False}.get(facts.get(key, "").casefold())

    def money(key):
        value = facts.get(key, "").replace(",", "").lstrip("$")
        return value if re.fullmatch(r"\d{1,9}(?:\.\d{1,2})?", value) else None

    events = []

    def add(key, kind, term="fall", before=None, after=None, removed=None, status=None):
        events.append(Event(term=term, event_type=kind, effective_date=None,
                            credits_before=before, credits_after=after, credits_removed=removed,
                            amount=money(key) if status else None, posting_status=status,
                            evidence_span=spans.get(key, key)))

    fall = integer("fall_initial")
    paid_at = integer("fall_at_payment")
    if fall is not None:
        add("fall_initial", "registration", after=fall)
    if "dropped_before_check" in facts:
        add("dropped_before_check", "withdrawal", before=fall, removed=integer("dropped_before_check"))
    if money("paid") is not None or paid_at is not None:
        add("paid" if money("paid") is not None else "fall_at_payment", "fall_payment",
            before=paid_at, status="posted" if money("paid") is not None else None)
    if "dropped_after_payment" in facts or (integer("fall_current") is not None and
            integer("fall_current") != (paid_at if paid_at is not None else fall)):
        key = "dropped_after_payment" if "dropped_after_payment" in facts else "fall_current"
        kind = "withdrawal" if key == "dropped_after_payment" or boolean("withdrawal") else "registration"
        add(key, kind, before=paid_at, after=integer("fall_current"), removed=integer("dropped_after_payment"))
    if facts.get("grade") in ("I", "F"):
        add("grade", "incomplete" if facts["grade"] == "I" else "earned_f")
    for key in ("posted_reversal", "pending_reversal"):
        if key in facts:
            add(key, "reversal", status=key.split("_")[0])
    if integer("spring_current") is not None:
        add("spring_current", "registration", "spring", before=integer("spring_initial"),
            after=integer("spring_current"))

    goal = data.goal
    if goal in ("percentage", "limit") and money("request") is not None:
        goal = "limit"
    if goal in ("remaining", "limit") and money("revised_cap") is not None and money("annual_max") is None:
        goal = "ledger"
    if goal == "limit" and not {"annual_max", "paid", "request"}.intersection(facts):
        if re.search(r"percent|ratio|porcentaje|full.time", question, re.I):
            goal = "percentage"
    if goal in ("percentage", "limit") and money("paid") and "dropped_after_payment" in facts:
        goal = "remaining"
    if facts.get("grade") and goal == "grade" and "spring_current" in facts and "full_time_year" in facts:
        goal = "credits"
    if goal in ("timing", "scope") and "loan_start" in facts:
        if re.search(r"exempt|appl(y|ies)|july|julio|exent", question, re.I):
            goal = "scope"
    annual = integer("full_time_year")
    period = data.loan_period
    if not period and annual and integer("spring_current") and (fall or paid_at):
        period = "fall-spring"
    return Case(language=data.language, intent=goal, loan_type=data.loan_type,
                loan_period=period, award_year=data.award_year, calendar=data.calendar,
                academic_year=facts.get("academic_year"), full_time=annual,
                eligible_maximum=money("annual_max"), requested_amount=money("request"),
                standard_proration=boolean("standard_proration"), continued_enrollment=boolean("attended"),
                adjusted=True if "posted_reversal" in facts else boolean("adjusted"),
                net_paid=money("ledger_net"), trace_paid=money("trace_paid"),
                product_version=data.product_version, reported_result=facts.get("reported_result"),
                conflicts=conflicts, unavailable=False, events=events, details=facts, structured=True)


def normalize(data, question):
    # Header values are shared. Per-file amounts, credits and events never are.
    reconcile(data, question)
    text = question.casefold().replace("–", "-")
    year = re.search(r"\b(20\d\d)-(\d\d)\b", text)
    if year and not data.award_year:
        data.award_year = year[0]
    if "semest" in text and data.calendar is None:
        data.calendar = "semester"
    if re.search(r"[¿¡]|\b(créditos|préstamo|semestres|otoño)\b", text):
        data.language = "es"
    files = data.files or [Profile(observations=[])]
    cases = [guard_adjustment(profile(f, data, question), question) for f in files]
    return cases[0].model_copy(update={"comparisons": [c.model_dump(mode="json") for c in cases[1:]]})
