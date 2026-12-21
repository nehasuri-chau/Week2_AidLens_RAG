"""Conservative two-semester example checks. No model-provided arithmetic."""
from decimal import Decimal as D


class Decision(Exception):
    def __init__(self, route, code, message):
        self.route, self.code, self.message = route, code, message
        super().__init__(message)


def check(case):
    es = case.language == "es"

    def stop(code, en, spanish, route="escalate"):
        raise Decision(route, code, spanish if es else en)

    def ask(code, en, spanish):
        stop(code, en, spanish, "clarify")

    if case.intent == "unsupported":
        stop("scope", "Outside this prototype. Refer to the appropriate specialist.",
             "Fuera del alcance. Consulte al especialista correspondiente.")
    if case.conflicts or (case.net_paid is not None and case.trace_paid is not None
                          and D(case.net_paid) != D(case.trace_paid)):
        stop("conflict", "Reconcile the conflicting records and verify their posting times.",
             "Concilie los registros contradictorios y verifique las fechas de contabilización.")
    if case.unavailable:
        stop("unavailable", "Ask a specialist to verify the unavailable facts.",
             "Solicite al especialista que verifique los datos no disponibles.")
    if case.comparisons:
        from .model import Case
        if case.intent not in ("percentage", "limit", "credits", "timing"):
            stop("comparison", "Review each loan separately.", "Revise cada préstamo por separado.")
        steps = []
        for i, item in enumerate([case.model_copy(update={"comparisons":[]})] +
                                 [Case.model_validate(row) for row in case.comparisons], 1):
            steps.extend(f"{'Caso' if es else 'File'} {i}: {step}" for step in check(item))
        return steps
    if case.intent == "ledger":
        if case.loan_type not in ("Direct Loan", "Direct Subsidized", "Direct Unsubsidized"):
            stop("loan", "Verify the loan type.", "Verifique el tipo de préstamo.")
        import re
        amount = case.details.get("revised_cap", "")
        payments = [e for e in case.events if e.event_type == "fall_payment"]
        if not re.fullmatch(r"\d{1,9}(?:\.\d{1,2})?", amount) or len(payments) != 1 or not payments[0].amount:
            ask("ledger_inputs", "Confirm the revised ceiling and original posted payment.",
                "Confirme el límite revisado y el pago original.")
        if payments[0].posting_status in ("pending", "scheduled") or any(
                e.event_type in ("adjustment", "reversal") and
                (e.event_type == "adjustment" or e.posting_status != "posted" or not e.amount) for e in case.events):
            ask("posted", "Confirm the posted entries.", "Confirme los movimientos contabilizados.")
        posted = sum((D(e.amount) for e in case.events if e.event_type == "reversal"), D(0))
        paid, cap = D(payments[0].amount), D(amount)
        if not posted and case.net_paid is None and case.adjusted is not False:
            ask("net", "Confirm net paid.", "Confirme el pago neto.")
        net = D(case.net_paid) if case.net_paid is not None else paid - posted
        if (not 0 <= net <= cap or (posted and paid - posted != net)
                or (case.trace_paid is not None and D(case.trace_paid) != net)
                or (case.adjusted is False and net != paid)):
            stop("ledger", "Reconcile the posted amounts.", "Concilie los importes.")
        return ([f"${paid:,.2f} − ${posted:,.2f} = ${net:,.2f}"] if posted else []) + [
            f"${cap:,.2f} − ${net:,.2f} = ${cap-net:,.2f}"]
    if case.intent not in {"remaining", "percentage", "limit"}:
        return []
    if case.standard_proration:
        stop("proration", "Verify standard proration separately. Do not apply a second reduction.",
             "Verifique el prorrateo por separado. No aplique otra reducción.")
    if not case.award_year or not case.loan_type or not case.loan_period or not case.calendar:
        ask("period", "Confirm the award year, loan type, calendar and terms covered.",
            "Confirme el año de concesión, tipo de préstamo, calendario y períodos cubiertos.")
    if (case.award_year.replace("–", "-") != "2026-27"
            or case.loan_type.lower() not in ("direct loan", "direct subsidized", "direct unsubsidized",
                                               "direct subsidized loan", "direct unsubsidized loan")
            or "semest" not in case.calendar.lower() or case.loan_period.lower() != "fall-spring"):
        stop("period", "Verify loan and period applicability before calculating.",
             "Verifique el préstamo y el período antes de calcular.")
    fall = spring = original = None
    reversed_amount = D(0)
    last_date = None
    for event in case.events:
        if event.effective_date and last_date and event.effective_date < last_date:
            stop("order", "Check the event sequence.", "Verifique el orden de los eventos.")
        last_date = event.effective_date or last_date
        kind = event.event_type
        if kind == "fall_payment":
            if original is not None or event.posting_status in ("pending", "scheduled"):
                stop("payment", "Reconcile posted payments.", "Concilie los pagos contabilizados.")
            original = event.amount
            fall = event.credits_before if event.credits_before is not None else fall
        elif kind == "registration":
            if event.term == "fall":
                fall = event.credits_after
            elif event.term == "spring":
                spring = event.credits_after
        elif kind == "withdrawal":
            if event.term != "fall":
                stop("timing", "Review withdrawal timing.", "Revise la fecha de la baja.")
            if event.credits_removed is not None and fall is not None:
                fall -= event.credits_removed
                if event.credits_after is not None and event.credits_after != fall:
                    stop("credits", "Reconcile fall credits.", "Concilie los créditos de otoño.")
            else:
                fall = event.credits_after
        elif kind in ("incomplete", "earned_f"):
            if case.continued_enrollment is None:
                ask("attendance", "Did the student attend and remain enrolled?",
                    "¿Asistió y siguió inscrito el estudiante?")
            if not case.continued_enrollment:
                stop("attendance", "Review attendance history.", "Revise la asistencia.")
        elif kind == "reversal" and event.posting_status == "posted" and event.amount:
            reversed_amount += D(event.amount)
        elif kind in ("adjustment", "reversal") and case.net_paid is None:
            ask("posted", "What is the confirmed net posted amount?",
                "¿Cuál es el importe neto contabilizado?")
        elif kind == "other":
            stop("event", "Review the additional event.", "Revise el evento adicional.")
    if case.intent == "remaining" and case.adjusted is None and not reversed_amount and (
            case.net_paid is None or (original is not None and D(case.net_paid) == D(original))):
        ask("adjustment", "Was the fall payment adjusted? If so, how much remains posted?",
            "¿Se ajustó el pago de otoño? Si es así, ¿cuánto quedó contabilizado?")
    if fall is None or spring is None or case.full_time is None:
        ask("credits", "Confirm both term enrollments and the full-time credits for the year.",
            "Confirme los créditos de ambos semestres y los de tiempo completo anual.")
    if min(fall, spring, case.full_time) <= 0 or fall + spring > case.full_time:
        stop("range", "Review enrollment outside this example.", "Revise la matrícula fuera del ejemplo.")
    raw = D(fall + spring) * 100 / case.full_time
    if raw % 1 == D("0.5"):
        stop("rounding", "Verify the rounding rule for a tie.", "Verifique cómo redondear el empate.")
    percent = round(raw)
    steps = [f"({fall} + {spring}) / {case.full_time} → {percent}%"]
    if case.intent == "percentage":
        return steps
    if case.eligible_maximum is None:
        ask("maximum", "What is the eligible annual maximum before reduction?",
            "¿Cuál es el máximo anual elegible antes de la reducción?")
    base = D(case.eligible_maximum)
    cap = base * percent / 100
    if cap != cap.quantize(D("0.01")):
        stop("precision", "Verify fractional cents.", "Verifique las fracciones de centavo.")
    steps.append(f"${base:,.2f} × {percent}% = ${cap:,.2f}")
    if case.requested_amount is not None:
        requested = D(case.requested_amount)
        steps.append(f"min(${cap:,.2f}, ${requested:,.2f}) = ${min(cap, requested):,.2f}")
        cap = min(cap, requested)
    if case.intent == "remaining":
        if original is None:
            ask("original", "How much was actually paid in fall?", "¿Cuánto se pagó en otoño?")
        paid = D(original)
        if case.adjusted and not reversed_amount and case.net_paid is None:
            ask("net", "What net amount remains posted?", "¿Qué importe neto quedó contabilizado?")
        net = D(case.net_paid) if case.net_paid is not None else paid - reversed_amount
        if ((case.adjusted is False and net != paid) or (reversed_amount and paid - reversed_amount != net)
                or (case.trace_paid is not None and D(case.trace_paid) != net) or not 0 <= net <= cap):
            stop("ledger", "Reconcile the ledger, adjustments and calculation trace.",
                 "Concilie los pagos, ajustes y el registro del cálculo.")
        if reversed_amount:
            steps.append(f"${paid:,.2f} − ${reversed_amount:,.2f} = ${net:,.2f}")
        steps.append(f"${cap:,.2f} − ${net:,.2f} = ${cap-net:,.2f}")
    return steps
