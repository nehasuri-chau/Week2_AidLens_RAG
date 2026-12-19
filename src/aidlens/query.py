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
