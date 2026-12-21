"""Versioned structured calls. Never forward exception bodies or secrets."""
import json
import re
from datetime import date
from typing import Literal

from openai import OpenAI
from pydantic import BaseModel, ConfigDict, field_validator

from .config import ROOT, OPENROUTER_URL, provider_settings


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid")

    @field_validator("amount", "eligible_maximum", "requested_amount", "net_paid",
                     "trace_paid", check_fields=False)
    @classmethod
    def money(cls, value):
        if value is not None and not re.fullmatch(r"\d{1,9}(?:\.\d{1,2})?", value):
            raise ValueError("Use nonnegative amounts with at most two decimal places")
        return value

    @field_validator("credits_before", "credits_after", "credits_removed",
                     "full_time", check_fields=False)
    @classmethod
    def credits(cls, value):
        if value is not None and not 0 <= value <= 200:
            raise ValueError("Invalid credit count")
        return value


class Event(Record):
    term: Literal["fall", "spring", "other"]
    event_type: Literal["fall_payment", "registration", "withdrawal", "incomplete",
                        "earned_f", "reversal", "adjustment", "other"]
    effective_date: date | None
    credits_before: int | None
    credits_after: int | None
    credits_removed: int | None
    amount: str | None
    posting_status: Literal["posted", "pending", "scheduled"] | None
    evidence_span: str


class LegacyCase(Record):
    language: Literal["en", "es"]
    intent: Literal["remaining", "limit", "percentage", "grade", "timing",
                    "scope", "proration", "product", "unsupported", "ledger", "credits", "issue"]
    loan_type: str | None
    award_year: str | None
    academic_year: str | None
    loan_period: str | None
    calendar: str | None
    full_time: int | None
    eligible_maximum: str | None
    requested_amount: str | None
    standard_proration: bool | None
    continued_enrollment: bool | None
    adjusted: bool | None
    net_paid: str | None
    trace_paid: str | None
    product_version: str | None
    reported_result: str | None
    conflicts: list[str]
    unavailable: bool
    events: list[Event]


class Case(LegacyCase):
    structured: bool = False
    details: dict[str, str] = {}
    comparisons: list[dict] = []


class Claim(Record):
    text: str
    source_id: str
    line: int


class Draft(Record):
    route: Literal["answer", "escalate"]
    claims: list[Claim]


class ProviderError(Exception):
    pass


PRIVATE = re.compile(
    r"@|https?://|\b\d{3}[- ]?\d{2}[- ]?\d{4}\b|\b\d{3}[- .]\d{3}[- .]\d{4}\b|"
    r"\b(?:student (?:id|number|name)|ssn|dob|date of birth|matrícula n[oº]|nombre del alumno)"
    r"\s*[:#=]?\s*\w+|sk-(?:or-|proj-)|\b(?:api[_ ]?key|password)\s*[:=]", re.I)


def safe(text):
    return bool(text.strip()) and len(text) <= 6000 and not PRIVATE.search(text)


def call(name, schema, payload, *, version="v1"):
    model, key = provider_settings()
    if not model or not key:
        raise ProviderError("Missing configuration")
    if version not in ("v1", "v2", "v3", "v4"):
        raise ValueError("Unknown prompt version")
    prompt = (ROOT / "prompts" / f"{name}-{version}.txt").read_text()
    try:
        with OpenAI(base_url=OPENROUTER_URL, api_key=key, timeout=25, max_retries=1) as client:
            response = client.chat.completions.parse(
                model=model, temperature=0, max_completion_tokens=1800,
                messages=[{"role": "system", "content": prompt},
                          {"role": "user", "content": json.dumps(payload, ensure_ascii=False)}],
                response_format=schema, extra_body={"provider": {"require_parameters": True}})
            parsed = response.choices[0].message.parsed
            if parsed is None:
                raise ValueError("No structured output")
            return parsed
    except Exception as exc:
        raise ProviderError(type(exc).__name__) from None


def guard_adjustment(case, text):
    """Never let an inferred negative stand in for payment history."""
    explicit = re.search(
        r"\b(no (?:prior |fall )?adjustments?(?! (?:ledger|history|details|data|info|records))|"
        r"not adjusted|wasn't adjusted|(?:payment|disbursement) (?:was |remained )?unchanged|"
        r"sin (?:ningún )?ajustes?|no hubo ajustes?|no se ajustó)\b", text, re.I)
    if case.adjusted is False and not explicit:
        return case.model_copy(update={"adjusted": None})
    return case


def extract(question, previous=None, reply="", *, version="v4"):
    if not safe(question) or (reply and not safe(reply)):
        raise ValueError("Use a short synthetic ticket without identifying details.")
    if previous and previous.adjusted is None and re.fullmatch(
            r"(no adjustment|not adjusted|sin ajuste|no hubo ajuste)[.! ]*", reply.strip(), re.I):
        return previous.model_copy(update={"adjusted": False,
                                           "details": {**previous.details, "adjusted": "false"}})
    if previous and re.fullmatch(r"(unknown|not available|i (do not|don't) know|no sé|no disponible)[.! ]*",
                                 reply.strip(), re.I):
        return previous.model_copy(update={"unavailable": True})
    reviewed = previous.model_dump(mode="json") if previous else None
    if reviewed and not safe(json.dumps(reviewed, ensure_ascii=False)):
        raise ValueError("Remove private data from the reviewed case.")
    payload = {"question": question, "reviewed": reviewed, "reply": reply}
    if version == "v4":
        from .intake import Intake, normalize
        return normalize(call("extract", Intake, payload, version=version), question + " " + reply)
    case = Case.model_validate(call("extract", LegacyCase, payload, version=version).model_dump())
    if previous and previous.adjusted is False and case.adjusted is False:
        return case
    return guard_adjustment(case, reply or question)
