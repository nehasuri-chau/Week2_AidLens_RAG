"""Independent cases for structured intake, citations and safe routing."""
from aidlens.intake import Intake, normalize
from aidlens.graph import workflow
from aidlens.model import Draft
from aidlens.retrieve import load


def ticket(goal, text, *files):
    profiles = [dict(observations=[dict(field=k, value=str(v), evidence=str(v))
                                  for k, v in row.items()]) for row in files]
    result = Intake(language="en", goal=goal, loan_type="Direct Subsidized",
                    calendar="semester", award_year="2026-27", loan_period="fall-spring",
                    conflicts=[], product_version=None, files=profiles)
    return normalize(result, text)


def investigate(c, q="Review this fictional case"):
    def unexpected_call(*args):
        raise AssertionError("Do not generate numeric prose")
    return workflow(load(), unexpected_call).invoke({"case":c, "question":q})


def test_comparison_keeps_denominators():
    c = ticket("percentage", "Compare two files.",
               dict(fall_initial=9,spring_current=12,full_time_year=30),
               dict(fall_initial=11,spring_current=13,full_time_year=30))
    r = investigate(c)
    assert r["route"] == "answer"
    assert r["steps"] == ["File 1: (9 + 12) / 30 → 70%", "File 2: (11 + 13) / 30 → 80%"]
    assert "differ" in r["claims"][-1].text


def test_nonzero_never_parrots_zero_example():
    c = ticket("remaining", "The payment was unchanged.",
               dict(full_time_year=30,fall_at_payment=15,dropped_after_payment=3,
                    spring_current=9,annual_max=6000,paid=2300,adjusted="false"))
    r = investigate(c)
    assert r["steps"][-1].endswith("$1,900.00")
    assert "leaves room" in r["claims"][-1].text
    assert len({c.source_id for c in r["claims"]}) == 2


def test_posted_vs_pending():
    fields = dict(revised_cap=4100,paid=3200)
    posted = investigate(ticket("ledger","Revised cap $4100; $3200 paid, $200 posted reversal.", dict(fields,posted_reversal=200)))
    assert posted["steps"][-1].endswith("$1,100.00")
    assert investigate(ticket("ledger","Revised cap $4100; $3200 paid, $200 pending reversal.", dict(fields,pending_reversal=200)))["route"] == "clarify"


def test_negative_scope_overrides_wrong_model():
    c = ticket("limit","Can you calculate a Pell award?", dict(credits=8))
    assert investigate(c)["code"] == "scope"


def test_spanish_request_cap():
    c = ticket("percentage","Pidió $3300. ¿Cuál es el máximo?",dict(fall_initial=12, spring_current=12,
               full_time_year=30,annual_max=5000,request=3300))
    r = investigate(c)
    assert "solicitud" in r["claims"][-1].text
    assert r["steps"][-1].endswith("$3,300.00")


def test_missing_ledger_is_not_confirmation():
    c = ticket("remaining","The file omits the adjustment history.",
               dict(annual_max=4000,full_time_year=24,paid=1600,adjusted="false",
                    fall_at_payment=12,spring_current=10))
    assert investigate(c)["code"] == "adjustment"


def test_wrong_language_rejected():
    c = ticket("timing","¿Cuándo se revisan los créditos?",dict())
    def english(*args):
        return Draft.model_validate(dict(route="answer",claims=[
            dict(text="Use the current enrollment for the payment.",source_id="FSA-2627-FAQ-16",line=1)]))
    assert workflow(load(),english).invoke(dict(question="Matrícula",case=c))["route"]=="escalate"


def test_comparison_never_combines_drops():
    q = ("Registration fell from 15 to 8 before payment. "
         "Another file records payment at 15 and the same drop afterward. Compare snapshots.")
    c = ticket("timing", q, dict(fall_at_payment=8))
    result = investigate(c, q)
    assert result["route"] == "answer"
    assert "At payment: 8" in result["steps"][0]
    assert "At payment: 15" in result["steps"][1]


def test_unreduced_maximum_is_not_a_ledger_cap():
    q = ("After a $1,200 payment at 12 fall credits the borrower withdrew from 2. "
         "No adjustment was made. Spring is 8. What remains?")
    c = ticket("remaining", q, dict(annual_max=4000, revised_cap=4000,
                                    full_time_year=24,paid=1200))
    assert c.intent == "remaining"
    assert investigate(c, q)["steps"][-1].endswith("$1,800.00")


def test_external_estimate_is_not_a_borrower_request():
    q = "The estimated result is $900. What is the actual annual limit?"
    c = ticket("limit",q,dict(fall_initial=9,spring_current=9,request=900,
                             annual_max=4400,full_time_year=24))
    assert c.requested_amount is None
    assert investigate(c, q)["steps"][-1].endswith("$3,300.00")


def test_credit_basis_equation_has_a_common_denominator():
    from aidlens.grounding import context_steps
    c = ticket("credits", "Which hours?", dict(fall_initial=13, spring_current=8, full_time_year=26))
    assert context_steps(c)[-1] == "(13 + 8) / 26 = 21 / 26"


def test_missing_information_can_be_unavailable():
    from aidlens.model import extract
    c = ticket("remaining", "Payment review", dict(annual_max=6000,full_time_year=24))
    assert investigate(extract("Payment review", c, "I don't know"))["code"] == "unavailable"


def test_same_snapshot_twice_is_not_an_extra_term():
    c = ticket("credits","Review the credits with an incomplete.",dict(
        fall_initial=14, fall_current=14, grade="I", attended="true",
        spring_initial=11, spring_current=7, full_time_year=28))
    r = investigate(c)
    assert r["route"] == "answer"
    assert r["steps"] == ["fall: 14 · spring: 7", "(14 + 7) / 28 = 21 / 28"]
    assert len(r["claims"]) == 3


def test_spanish_enrollment_percentage():
    c = ticket("percentage","¿Qué porcentaje anual corresponde?", dict(
        fall_initial=11, spring_current=10, full_time_year=28))
    r = investigate(c)
    assert r["route"] == "answer" and "porcentaje" in r["claims"][0].text
    assert r["steps"] == ["(11 + 10) / 28 → 75%"]
