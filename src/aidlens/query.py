"""Separate boilerplate scope headers from substantive retrieval text."""
import re

HEADER = re.compile(
    r"^(?=[^.?!]{0,125}\b\d{4}[-–]\d{2,4}\b)(?=[^.?!]{0,125}\bsemest\w*)"
    r"(?=[^.?!]{0,125}\b(?:direct|directo)\b)"
    r"(?:\d{4}[-–]\d{2,4}|[\s,;:/-]|\b(?:direct|directo|subsidized|unsubsidized|"
    r"préstamo|no|subsidiado|semestre|semester|semestral|program|programa|loan)\b)+"
    r"\.\s+(?=\S)", re.I)


def focus(question):
    return HEADER.sub("", question, count=1)


# Expand domain vocabulary, not source IDs. All modes use the same question.
VOCABULARY = (
    (r"incomplete|nonpassing|earned|incompleto|calificación|aprobados",
     "incomplete earned F no credit nonpassing grade attendance enrollment"),
    (r"estimate|packaging|eligibility check|before.*payment|snapshot|registered for",
     "when to check enrollment estimates eligibility determination actual disbursement"),
    (r"withdraw|drop|baja|ceased",
     "enrollment changes after valid disbursement withdrawal prior payment"),
    (r"reversal|ledger|net paid|refund|reversión",
     "posted adjustment reconcile net payments calculation trace"),
    (r"full.time|annual percentage|ratio|round|ceiling|tiempo completo|porcentaje|annual max",
     "calculating enrollment percentage divide enrolled credits full-time nearest whole percent"),
    (r"request|pidió|solicitud",
     "requested amount versus annual maximum reduced ceiling"),
    (r"final|graduat|prorat|remaining period|short program",
     "standard loan proration short program final remaining period double reduction"),
    (r"june|july|bbay|crossover|parent plus|julio|junio",
     "award year loan period scope disbursements excluded"),
)


def expand(question):
    text = focus(question)
    if re.search(r"\b(?:CC|FSA)-[\w-]+", text, re.I):
        return text
    return " ".join([text] + [terms for pattern, terms in VOCABULARY
                              if re.search(pattern, text, re.I)])
