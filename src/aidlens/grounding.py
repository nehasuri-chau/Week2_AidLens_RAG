"""Bind computed statements to reviewed evidence, not model-generated amounts."""
from decimal import Decimal
import re

from .model import Claim, Draft

RATIO = "FSA-2627-H4-RATIO"
SCOPE = "FSA-2627-H4-SCOPE"
FAQ = "FSA-2627-FAQ-"


def lines(row):
    return [s for s in row["text"].splitlines()
            if s.strip() and not s.startswith(("#", chr(96)*3))]


def authority(c):
    """Evidence by operation. IDs are corpus references, never benchmark labels."""
    groups = []
    kinds = {e.event_type for e in c.events}
    if c.intent in ("remaining", "percentage", "limit"):
        groups.append(RATIO)
        if c.intent == "remaining":
            groups.append(FAQ+"17")
        if c.intent == "percentage":
            groups.append(SCOPE)
        if c.requested_amount is not None:
            groups.append(FAQ+"15")
    if c.intent == "ledger":
        groups.append("CC-PRD-101")
    if c.intent == "grade" or (c.intent in ("credits","timing","remaining") and kinds & {"incomplete","earned_f"}):
        groups.append(FAQ+"18")
    if c.intent in ("credits","timing"):
        groups.append(FAQ+"16")
        if c.full_time and any(e.term == "spring" for e in c.events):
            groups.append(RATIO)
        if c.comparisons or "withdrawal" in kinds:
            groups.append("FSA-2627-H4-CHANGE")
    if c.intent == "scope":
        groups.append(SCOPE)
    if c.intent == "proration":
        groups.append("FSA-2627-H5-PRORATE")
        if c.standard_proration or "standard_prorated_cap" in c.details:
            groups.append(FAQ+"14")
    if c.intent in ("issue","product"):
        if kinds & {"incomplete","earned_f"}:
            groups.append("CC-MAN-202")
        if "fall_payment" in kinds or "batch_percent" in c.details:
            groups.append("CC-PRD-101")
    return [[s] for s in dict.fromkeys(groups)]


def calculation_draft(c, hits, steps):
    """Generate bilingual wording from approved operations and exact source lines."""
    es = c.language == "es"
    claims = []
    sources = {r["source_id"]:r for r in hits}

    def add(sid, anchor, en, spanish):
        row = sources.get(sid)
        if not row:
            raise ValueError("Missing authority")
        line = next((i for i, s in enumerate(lines(row),1) if anchor in s), None)
        if not line:
            raise ValueError("Source changed: review the operation")
        claims.append(Claim(text=spanish if es else en, source_id=sid, line=line))

    if c.intent == "ledger":
        add("CC-PRD-101", "Subtract posted net payments",
            "The fictional product design subtracts net posted payments from the supplied revised limit. The result below is a ceiling, not a verified payment.",
            "El diseño ficticio resta los pagos netos contabilizados del límite revisado. El resultado es un máximo, no un pago verificado.")
    else:
        add(RATIO, "nearest whole percent",
            "Use both terms and round the annual enrollment percentage before applying it to the eligible maximum.",
            "Sume los dos semestres y redondee el porcentaje anual antes de aplicarlo al máximo elegible.")
        if c.intent == "percentage":
            rates = [line.split("→")[-1].strip() for line in steps]
            if len(rates)>1:
                same = len(set(rates)) == 1
                en = "The files have the same annual percentage." if same else "The annual percentages differ."
                es_text = "Los porcentajes anuales coinciden." if same else "Los porcentajes anuales difieren."
            elif rates == ["100%"]:
                en, es_text = "Full-time enrollment does not reduce this ceiling.", "La matrícula completa no reduce este límite."
            else:
                en, es_text = "The percentage below applies to the annual limit.", "El porcentaje indicado se aplica al límite anual."
            add(SCOPE, "Direct Subsidized",
                "The schedule covers student Direct Subsidized and Unsubsidized loans. " + en,
                "El ajuste cubre los préstamos directos subsidiados y no subsidiados. " + es_text)
        if c.requested_amount is not None:
            add(FAQ+"15", "lower of the request",
                "Do not reduce the request itself. Use the lower of the request and the reduced ceiling.",
                "No se reduce la solicitud en sí. Use el menor entre la solicitud y el límite reducido.")
        if c.intent == "remaining":
            zero = steps[-1].endswith("= $0.00")
            add(FAQ+"17", "already paid",
                ("Net payments exhaust the revised ceiling." if zero else
                 "Subtracting the net payment leaves room under the revised ceiling, not a guaranteed award."),
                ("El pago neto agota el límite revisado." if zero else
                 "Al restar el pago neto queda margen bajo el límite revisado, no una ayuda garantizada."))
        if [FAQ+"18"] in authority(c):
            add(FAQ+"18", "nonpassing grade", "Do not treat the grade alone as a withdrawal.",
                "La nota por sí sola no constituye una baja.")
    return Draft(route="answer", claims=claims)


def language_ok(text, language):
    words = re.findall(r"[a-záéíóúñü]+", text.casefold())
    es = sum(w in {"el","de","la","un","una","los","las","del","en","por","para","que","se","al","es","sin","con","y"} for w in words)
    en = sum(w in {"the","of","with","and","to","a","from","in","is","an","at","should","for","does","on","not","use"} for w in words)
    return es > en if language == "es" else en >= es


def context_steps(c):
    """Visible facts for non-monetary decisions; no extrapolated loan amount."""
    es = c.language == "es"
    d = c.details
    if c.intent == "proration" and c.standard_proration:
        value = d.get("standard_prorated_cap", "")
        if re.fullmatch(r"\d{1,9}(?:\.\d{1,2})?", value):
            return [("Límite prorrateado" if es else "Supplied prorated ceiling") + f": ${Decimal(value):,.2f}"]
    if c.intent not in ("credits", "grade", "timing", "issue"):
        return []
    from .model import Case
    results = []
    for i, file in enumerate([c]+[Case.model_validate(row) for row in c.comparisons],1):
        parts = []
        for e in file.events:
            if e.event_type == "registration" and e.credits_after is not None:
                label = {"fall":"Otoño", "spring":"Primavera"}.get(e.term,e.term) if es else e.term
                parts.append(f"{label}: {e.credits_after}")
            if e.event_type == "fall_payment" and e.credits_before is not None and (
                    e.amount or c.comparisons or c.intent in ("timing","issue")):
                parts.append(("Al pagar" if es else "At payment")+f": {e.credits_before}")
            if e.event_type == "withdrawal" and e.credits_removed:
                parts.append(("Baja" if es else "Dropped")+f": {e.credits_removed}")
        if parts:
            results.append((f"{'Caso' if es else 'File'} {i}: " if c.comparisons else "")+" · ".join(parts))
        latest = {e.term:e.credits_after for e in file.events if e.event_type=="registration"
                  and e.credits_after is not None}
        if (set(latest)=={"fall","spring"} and file.full_time
                and not any(e.event_type=="withdrawal" for e in file.events)):
            hours = [latest["fall"], latest["spring"]]
            results.append(f"({hours[0]} + {hours[1]}) / {file.full_time} = {sum(hours)} / {file.full_time}")
    if c.intent == "issue" and c.full_time and c.details.get("batch_percent"):
        from .calculate import check, Decision
        current = c.model_copy(update={"intent":"percentage"})
        old = current.model_copy(update={"events":[e for e in c.events
            if e.event_type=="fall_payment" or e.term=="spring"]})
        try:
            results.extend([("Anterior: " if es else "Payment snapshot: ")+check(old)[0],
                            ("Actual: " if es else "Current snapshot: ")+check(current)[0]])
        except Decision:
            pass
    return results


def anchored_policy(c, hits):
    """Only use curated excerpts when the necessary conditions are explicit."""
    es = c.language == "es"
    claims = []
    def cite(sid, phrase, english, spanish):
        row = next((r for r in hits if r["source_id"] == sid), None)
        if not row:
            raise ValueError("Source was not retrieved")
        pos = next((n for n, line in enumerate(lines(row),1) if phrase in line), None)
        if not pos:
            raise ValueError("Unrecognized source revision")
        claims.append(Claim(text=spanish if es else english, source_id=sid, line=pos))

    if (c.intent == "credits" and not c.comparisons and c.full_time
            and {e.term for e in c.events if e.event_type=="registration" and e.credits_after is not None} == {"fall","spring"}
            and not any(e.event_type=="withdrawal" for e in c.events)):
        if [FAQ+"18"] in authority(c):
            if not c.continued_enrollment:
                raise ValueError("Attendance not verified")
            cite(FAQ+"18","nonpassing grade",
                 "Keep the registered credits for courses with confirmed continued attendance. A grade alone is not a withdrawal.",
                 "Conserve los créditos inscritos con asistencia confirmada. Una nota por sí sola no es una baja.")
        cite(FAQ+"16","eligibility determination",
             "Use the updated enrollment at the eligibility review, not an earlier estimate.",
             "Use la matrícula actualizada al revisar la elegibilidad, no la estimación previa.")
        cite(RATIO,"enrolled credits",
             "Add the current fall and spring hours once each, then compare that total with the full-time year.",
             "Sume los créditos actuales de otoño y primavera una sola vez y compare el total con el año completo.")
    elif (c.intent in ("credits","grade") and not c.comparisons and c.continued_enrollment
          and c.details.get("withdrawal") == "false" and [FAQ+"18"] in authority(c)
          and not any(e.event_type=="withdrawal" for e in c.events)):
        cite(FAQ+"18","nonpassing grade",
             "Use the registered hours, not just passed hours. With continued attendance and no withdrawal, the grade alone does not reduce enrollment.",
             "Use los créditos inscritos, no solo los aprobados. Con asistencia continua y sin baja, la calificación por sí sola no reduce la matrícula.")
        if c.intent=="credits":
            cite(FAQ+"16","eligibility determination",
                 "Check the applicable registration again before the next payment.",
                 "Vuelva a verificar la matrícula antes del próximo desembolso.")
    elif c.intent=="proration" and c.standard_proration and c.details.get("standard_prorated_cap"):
        cite("FSA-2627-H5-PRORATE", "final period",
             "Standard proration sets the maximum for a qualifying short final undergraduate period.",
             "El prorrateo estándar fija el máximo para el período final corto que cumple los requisitos.")
        cite(FAQ+"14", "do not also apply",
             "Keep the supplied ceiling. Do not reduce it again for the same hours.",
             "Conserve el límite indicado sin reducirlo de nuevo por los mismos créditos.")
    elif c.intent=="timing" and c.comparisons and "dropped_before_check" in c.details and any(
            "dropped_after_payment" in other["details"] for other in c.comparisons):
        cite(FAQ+"16", "eligibility determination",
             "For a drop before the check, use the revised enrollment at payment.",
             "Si la baja fue anterior a la revisión, use la matrícula actualizada al pagar.")
        cite("FSA-2627-H4-CHANGE", "prior payment",
             "For a later drop, preserve the valid original snapshot and reassess before the next payment. A later drop alone does not require a return.",
             "Si la baja fue posterior, conserve la matrícula inicial válida y revise antes del próximo pago. La baja por sí sola no exige devolverlo.")
    elif c.intent=="issue" and c.details.get("batch_percent") and c.details.get("interactive_percent") and any(
            h["source_id"]=="CC-JIRA-103" for h in hits):
        cite("CC-JIRA-103", "overnight job",
             "A similar reproduction reused payment-time hours overnight. Compare both job inputs, timestamps and deployed build before attributing the discrepancy to that defect.",
             "Un caso similar reutilizó la matrícula inicial durante el proceso nocturno. Compare los datos, fechas y versión antes de atribuirle el problema.")
        cite("CC-PRD-101", "updated fall enrollment",
             "The intended spring review uses updated enrollment and net payments. The two calculations compare hypotheses, not verified execution.",
             "El diseño usa la matrícula actualizada y los pagos netos. Los cálculos comparan hipótesis, no una ejecución verificada.")
    elif c.intent=="issue" and c.details.get("grade")=="I" and c.details.get("withdrawal")=="true" and any(
            h["source_id"]=="CC-JIRA-203" for h in hits):
        cite("CC-JIRA-203", "no registration change",
             "The grade-import reproduction assumes no real registration change. A verified withdrawal differs from that condition.",
             "La reproducción supone que no hubo cambio de matrícula. Una baja real no cumple esa condición.")
        cite("CC-MAN-202", "course event stream",
             "Compare the registration and grade timestamps. A later grade import cannot explain an earlier withdrawal.",
             "Compare las fechas de matrícula y calificación. Una importación posterior no explica una baja anterior.")
    else:
        return None
    return Draft(route="answer", claims=claims)
