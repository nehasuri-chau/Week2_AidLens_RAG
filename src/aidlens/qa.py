"""One-change test proposals derived from the reviewed timeline, never live actions."""
from decimal import Decimal

from .calculate import Decision, check


def inventory(engine):
    return {r["source_id"]: r for r in engine.rows if r["source_type"] == "regression"}


def scenarios(case, engine):
    specs = inventory(engine)
    records = {r["source_id"]: r for r in engine.rows}
    proposals = []
    if case.intent == "unsupported" or not specs:
        return proposals

    def add(title, change, expectation, source, related, difference, variant=None):
        if source not in records:
            return
        # Explicit subject mappings for the five reviewed v1 specifications.
        # A related test is not a claim that the exact variation is covered.
        matches = [f"CC-REG-{n}" for n in related if f"CC-REG-{n}" in specs]
        steps = []
        if variant is not None and variant.intent in ("remaining", "percentage", "limit"):
            try:
                steps = check(variant)
            except Decision as decision:
                expectation += " " + decision.message
        proposals.append(dict(title=title, change=change, expectation=expectation,
                              source=source, related=matches, difference=difference, steps=steps))

    kinds = [e.event_type for e in case.events]
    if "withdrawal" in kinds and "fall_payment" in kinds:
        before = kinds.index("withdrawal") < kinds.index("fall_payment")
        add("Withdrawal timing", "Before payment → after payment" if before else
            "After payment → before the first eligibility check",
            "Use the enrollment snapshot at each eligibility check. Preserve any valid earlier payment.",
            "FSA-2627-FAQ-16", [109], "109 tests a withdrawal after payment, not before.")
    if "withdrawal" in kinds and "incomplete" not in kinds:
        add("Grade instead of withdrawal", "Withdrawal → incomplete on the same course",
            "Verify continued enrollment. A grade alone must not create a drop.",
            "FSA-2627-FAQ-18", [209, 109],
            "209 assumes continued enrollment and a three-credit incomplete. Verify hours and attendance.")
    elif "incomplete" in kinds or "earned_f" in kinds:
        add("Separate registration event", "Add a confirmed course withdrawal before grade import",
            "Use the effective enrollment change independently of the grade.",
            "FSA-2627-H4-CHANGE", [209], "209 has no real withdrawal. Check both event timestamps.")
    if "fall_payment" in kinds and case.adjusted is False and case.net_paid is None:
        original = next(e.amount for e in case.events if e.event_type == "fall_payment")
        if original and Decimal(original) >= 100 and not {"reversal","adjustment"}.intersection(kinds):
            # One new ledger posting, not an inferred change in the original case.
            net = str(Decimal(original) - 100)
            add("Posted reversal", "No adjustment → one posted $100 reversal",
                "Reconcile the new net posted amount with the calculation trace.",
                "CC-PRD-101", [109], "109 assumes no adjustment. Check the posted reversal path.",
                case.model_copy(update={"adjusted": True, "net_paid": net}))
    elif case.intent == "remaining" and case.adjusted is None and case.net_paid is None:
        add("Confirm payment history", "Unknown adjustment → confirmed unchanged",
            "Recheck the remaining balance using the original payment.",
            "CC-PRD-101", [109], "Compare the original payment and enrollment to 109.",
            case.model_copy(update={"adjusted": False}))
    if case.full_time and case.intent in ("remaining","percentage","limit"):
        new = case.full_time + 2
        add("Full-time definition", f"Annual denominator: {case.full_time} → {new} credits",
            "For this hypothetical institution, recompute and round the percentage before multiplication.",
            "FSA-2627-H4-RATIO", [309], "309 uses 24 annual credits. Check the alternative denominator.",
            case.model_copy(update={"full_time": new}))
    if case.award_year in ("2026-27", "2026–27"):
        add("Award-year boundary", "Assigned award year: 2026–27 → 2025–26",
            "Check period start and year compatibility. Do not carry over the current-year calculation.",
            "FSA-2627-H4-SCOPE", [409], "409 tests a June start assigned to the newer year only.")
    if case.intent == "proration":
        add("Completion status", "Toggle final-period status for the same undergraduate program",
            "Verify program length before selecting standard proration. Never double-reduce.",
            "FSA-2627-H5-PRORATE", [509], "509 assumes confirmed completion, not an ongoing program.")
    if case.conflicts or (case.trace_paid and case.net_paid and Decimal(case.trace_paid) != Decimal(case.net_paid)):
        add("Reconcile trace", "Replace the stale trace with a same-cutoff trace matching the ledger",
            "Recheck all inputs before clearing the conflict. Agreement alone does not prove correctness.",
            "CC-MAN-102", [109], "109 checks an unchanged payment, not conflicting traces.")
    return proposals
