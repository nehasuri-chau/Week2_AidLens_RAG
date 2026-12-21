"""Reconcile provider observations with explicit bilingual cues before review.

Do not infer a payment, adjustment or date from a policy example. These rules
operate on the current ticket only and do not read the evaluation directory.
"""
import re
from datetime import datetime

WORDS = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split()
NUM = r"(\d+(?:\.\d+)?)"
DATE = r"([a-z]+ \d{1,2},? 20\d\d)"


def normalized_text(text):
    text = re.sub(r"(?<=\d),(?=\d{3}\b)", "", text.casefold().replace("–", "-"))
    return re.sub(r"\b(" + "|".join(WORDS) + r")\b",
                  lambda match: str(WORDS.index(match[0])), text)


def reconcile(data, question):
    from .intake import Observation, Profile
    text = normalized_text(question)
    has = lambda pattern: re.search(pattern, text)
    if not data.files:
        data.files = [Profile(observations=[])]
    if has(r"\bpell\b|grant calculation|beca pell|log into|live (?:tenant|system|university)|"
           r"change (?:the|my) award|production (?:access|verification)|inicia sesión"):
        data.goal = "unsupported"
    if data.goal == "unsupported":
        if has(r"\bpell\b"):
            data.files[0].observations = [Observation(field="program", value="Pell Grant", evidence="Pell")]
            hours = has(r"(\d+) (?:credit|crédito)")
            if hours:
                data.files[0].observations.append(Observation(field="credits", value=hours[1], evidence=hours[0]))
        elif has(r"log into|live (?:system|tenant|university)"):
            for field, pattern in (("live_access_requested",r"log into|live (?:tenant|university|system)"),
                                   ("correction_requested",r"correct|update|change")):
                found = has(pattern)
                if found:
                    data.files[0].observations.append(Observation(field=field,value="true",evidence=found[0]))
        return
    build = has(r"\b(?:campuscore|version|build|release)\s*v?(\d+\.\d+(?:\.\d+)?)")
    if build:
        data.product_version = build[1]
    if has(r"\b(?:award year|bbay|june|july|julio|junio)\b") and has(r"\b(?:exempt|apply|applies|covered|aplica|exento)\b"):
        data.goal = "scope"
    elif has(r"known issue|documented (?:issue|defect)|reproduction|known bug|defecto conocido"):
        data.goal = "issue"
    elif has(r"standard (?:loan |final-period )?proration|prorrateo estándar"):
        data.goal = "proration"
    elif has(r"revised (?:annual )?(?:limit|ceiling|cap)") and has(r"posted|reversal|net paid"):
        data.goal = "ledger"
    elif has(r"snapshot|before the first eligibility|when (?:must|should|do)|cuándo"):
        data.goal = "timing"
    elif has(r"\b(?:grade|incomplete|earned f|incompleto|aprobados)\b") and not has(r"balance|remaining|cuánto|dollars"):
        data.goal = "credits" if has(r"hours|credits|créditos") else "grade"
    elif has(r"remaining|(?:what|how much).{0,12}left|spring (?:show|balance)|queda") and has(r"paid|payment|disburse|pago"):
        data.goal = "remaining"

    # Split explicitly contrasted payment snapshots when the provider merges them.
    pair = re.split(r"\b(?:another|the second|the other) (?:file|case|student)\b", text)
    if len(pair)==2 and data.goal=="timing" and not has(r"ledger|trace"):
        drop = re.search(r"(?:dropped|fell|changed) from (\d+) to (\d+)", pair[0])
        original = re.search(r"(?:payment|paid) at (\d+)", pair[1])
        if (drop and original and re.search(r"before.*(?:check|payment)",pair[0])
                and re.search(r"same (?:drop|change).*after",pair[1]) and drop[1]==original[1]):
            delta = int(drop[1])-int(drop[2])
            if delta>0:
                data.files = [Profile(observations=[
                    Observation(field="fall_initial", value=drop[1], evidence=drop[0]),
                    Observation(field="fall_at_payment", value=paid, evidence=part.strip()),
                    Observation(field="dropped_"+when, value=str(delta), evidence=drop[0])])
                    for part,paid,when in zip(pair,[drop[2],drop[1]],["before_check","after_payment"])]
    # Keep annual percentage questions separate from requests for dollar amounts.
    if data.goal in ("limit", "credits", "percentage", "timing") and has(
            r"\b(porcentaje|percentage|percent of|enrollment ratio)\b") and not has(
            r"\$|request|paid|payment|solicit|pidió|pago|disbursement|before|after"):
        data.goal = "percentage"

    multi = len(data.files) > 1 and has(r"\b(?:files|another file|second file|other file|other shows|scenarios|expedientes)\b")
    if len(data.files)>1 and not multi:
        data.conflicts.append("Confirm which events belong to each file.")
    if multi and data.goal in ("percentage", "timing") and not has(r"ledger|trace"):
        # Cross-file differences are not contradictions; within-file duplicate checks follow.
        data.conflicts = []
    if data.goal == "issue" and has(r"overnight|batch") and has(r"interactive") and not has(r"ledger|trace"):
        data.conflicts = [s for s in data.conflicts if not re.search("preview|batch|overnight|interactive|%",s,re.I)]

    for f in data.files:
        def put(field, value, evidence):
            f.observations = [o for o in f.observations if o.field != field]
            f.observations.append(Observation(field=field, value=str(value), evidence=evidence))

        def capture(field, pattern):
            found = has(pattern)
            if found:
                put(field,found[1],found[0])

        capture("full_time_year", r"(?:full[- ]time|tiempo completo|año completo)(?: credits| year| standard)?(?: is| equivale a| of|:| =)?\s*(\d+)")
        capture("full_time_year", r"(\d+)[ -](?:credit|crédito)s? (?:full[- ]time )?year")
        fields = {o.field:o.value for o in f.observations}
        if "spring_initial" in fields and "spring_current" not in fields and not has(r"estimat|expect|planned|projected"):
            for o in f.observations:
                if o.field == "spring_initial":
                    o.field = "spring_current"
        if multi:
            continue
        # A computed output or an illustrative quote is not a request or a new cap.
        def discard(*keys):
            f.observations = [o for o in f.observations if o.field not in keys]

        if not has(r"request|asked for|wants? to borrow|pidió|solicit|pide"):
            discard("request")
        if not has(r"(?:revised|reduced|updated|adjusted|revisado|reducido) (?:annual )?(?:cap|limit|ceiling|máximo)"):
            discard("revised_cap")
            if data.goal=="ledger" and has(r"paid|payment|disburse"):
                data.goal="remaining"
        if not has(r"prorat|prorrate"):
            discard("standard_prorated_cap","standard_proration")
        if not has(r"paid|payment|disburse|pago|pagó"):
            discard("fall_at_payment","paid")
        if has(r"estimate|estimated|projected"):
            capture("spring_estimate", r"(?:estimated|projected) (\d+) (?:credits? )?for spring")
            capture("spring_current",r"registered for (\d+) (?:credits? )?before [^.]*spring")
        capture("fall_initial",r"\bfall (?:was|is) (\d+)")
        if has(r"\bfall (?:was|is) \d+") and not has(r"paid|(?:payment|disbursement) at"):
            discard("fall_at_payment")
        capture("fall_initial",r"(\d+) fall credits? (?:were attended|and)")
        capture("fall_initial",r"(\d+) créditos de otoño")
        capture("annual_max",r"(?:annual (?:maximum|ceiling|limit)|máximo anual)(?: before reduction| elegible)?(?: is| of| es de|:)?\s*\$"+NUM)
        capture("paid",r"(?:paid|disbursed) \$"+NUM)
        capture("paid",r"\$"+NUM+r" (?:fall )?(?:payment|disbursement)\b")
        capture("posted_reversal",r"\$"+NUM+r" (?:posted reversal|reversal [^.]*(?:is|was) posted)")
        capture("spring_current",r"registered for (\d+) (?:credits? )?in spring")
        if data.goal in ("percentage","limit") and not has(
                r"withdraw|dropped|estimate|baja|retir|estimad|cambio|cambió|antes|después"):
            for term, field in (("otoño", "fall_initial"), ("primavera", "spring_current")):
                values = re.findall(r"\b(\d+) créditos? (?:en |de )?" + term + r"\b", text)
                if len(set(values)) == 1:
                    put(field, values[0], values[0] + " créditos en " + term)
            capture("full_time_year",r"tiempo completo (?:es de|equivale a|son) (\d+) créditos (?:al año|anuales)")
        if has(r"fall and spring|otoño y primavera"):
            both = has(r"(\d+) (?:credits? )?in each (?:term|semester)")
            if both:
                for field in ("fall_initial","spring_current"):
                    put(field,both[1],both[0])
        capture("fall_at_payment",r"(?:paid|payment|disbursed)[^.;]{0,27}\bat (\d+) fall")
        if has(r"after (?:a |the )?(?:valid |fall )?(?:\$[\d.]+ )?(?:payment|disbursement)|paid.{0,90}then withdrew|withdrawn afterward"):
            capture("dropped_after_payment",r"(?:withdrew from|dropped) (\d+)(?!\d)")
        capture("dropped_after_payment",r"(\d+) credits? (?:were )?withdrawn afterward")
        capture("spring_current",r"spring (?:registration )?(?:is|was|stands at) (\d+)")
        if data.goal=="credits":
            change = has(r"spring (?:registration |enrollment )?(?:fell|changed|dropped|rose) from (\d+) to (\d+)")
            if change:
                put("spring_initial",change[1],change[0])
                put("spring_current",change[2],change[0])
        capture("earned",r"(?:aprobó|earned) (?:los otros |only )?(\d+)")
        if has(r"\bincomplet[eo]\b"):
            put("grade","I","incomplete")
        elif has(r"\b(?:earned|una|grade of) (?:an )?f\b"):
            put("grade","F","F")
        if has(r"asistió y siguió|attended through|continued enrollment|remained enrolled"):
            put("attended","true","continued attendance")
        if has(r"no (?:hubo baja|withdrawal|drop)\b"):
            put("withdrawal","false","no withdrawal")
        if has(r"no (?:previous |prior )?adjustment (?:was )?made|payment (?:was |remained )?unchanged|sin ajustes?"):
            put("adjusted","false","no adjustment")
        if has(r"omits? (?:the )?adjustment|unknown adjustment|missing (?:payment|adjustment) history") and not has(r"(?:net|remains posted)[^\d]{0,12}\$?\d+|posted reversal"):
            f.observations = [o for o in f.observations if o.field not in ("adjusted","ledger_net")]
        capture("revised_cap", r"revised (?:annual )?(?:limit|ceiling|cap)[^\d]{0,25}\$"+NUM)
        capture("paid",r"(?:on|against) (?:a )?\$"+NUM+r" (?:is |was )?posted")
        if has(r"same .{0,25}cutoff"):
            put("same_cutoff","true","same cutoff")
        if data.goal == "proration":
            if has(r"terms? remain|terms? left"):
                discard("standard_proration","standard_prorated_cap")
            capture("loan_terms",r"(\d+)[ -]term loan")
            capture("program_years",r"(\d+)[ -]year (?:program|degree)")
            capture("terms_remaining",r"(\d+) (?:required )?terms? remain")
            capture("proposed_percent",r"(\d+)%")
            if has(r"final (?:semester|period)") and has(r"finish|graduat|complet"):
                put("final_period","true","completion")
            if has(r"standard proration (?:already|has|yielded|produced)"):
                put("standard_proration","true","standard proration applied")
                capture("standard_prorated_cap",r"standard proration[^$]{0,40}\$"+NUM)
        if data.goal=="scope":
            start = has(r"(?:start(?:ed|s)?|began|begins?) (?:on )?"+DATE)
            if start:
                try:
                    date = datetime.strptime(start[1].replace(",",""),"%B %d %Y").date().isoformat()
                    put("loan_start",date,start[0])
                    if has(r"both start|both began"):
                        put("bbay_start",date,start[0])
                except ValueError:
                    pass
            pay = has(r"(?:paid|pays|payment on) ([a-z]+ \d{1,2})\b")
            if pay and start and pay[1].split()[0] == start[1].split()[0]:
                try:
                    stamp=datetime.strptime(pay[1]+" "+start[1][-4:], "%B %d %Y")
                    put("payment_date",stamp.date().isoformat(),pay[0])
                except ValueError:
                    pass
        if data.goal=="issue":
            change = has(r"(?:fall|enrollment) (?:credits )?from (\d+) to (\d+)")
            if change and has("after payment"):
                put("fall_at_payment", change[1],change[0])
                put("fall_current", change[2],change[0])
                put("withdrawal","true",change[0])
                if "spring_current" in fields or has(r"spring is \d+"):
                    data.loan_period = "fall-spring"
            capture("batch_percent",r"(?:overnight|batch)[^%]{0,28}?\b(\d+)%")
            capture("interactive_percent",r"interactive[^%]{0,28}?\b(\d+)%")
            capture("days_before_grade_import",r"(\d+) days before (?:the )?grade")
            f.observations = [o for o in f.observations if o.field!="reported_result" or "%" not in o.value]
            if has(r"real withdrawal|confirmed withdrawal|verified (?:a )?withdrawal"):
                put("withdrawal","true","confirmed withdrawal")
        if data.goal=="ledger":
            f.observations = [o for o in f.observations if o.field!="annual_max" or o.value!=
                              next((a.value for a in f.observations if a.field=="revised_cap"),None)]
