"""AidLens · Streamlit investigation workspace."""
from uuid import uuid4

import streamlit as st
from pydantic import ValidationError
from aidlens.config import provider_settings
from aidlens.graph import review, lines, workflow
from aidlens.ingest import corpus
from aidlens.model import Case, Event, ProviderError, safe
from aidlens.retrieve import cached_retriever
from aidlens.qa import inventory, scenarios

st.set_page_config(page_title="AidLens | Case review", page_icon="🔎", layout="wide")
st.markdown("""
<style>
#MainMenu,footer,[data-testid="stToolbar"] {display:none}
.stMainBlockContainer{max-width:1160px;padding:2.4rem 3rem 5rem}
h1,h2,h3{letter-spacing:-.035em} h1{font-weight:650}
.brand{display:flex;align-items:center;gap:12px;font-size:25px;font-weight:750;letter-spacing:-1px}
.brand small{font-weight:500;font-size:13px;letter-spacing:0;color:#59736e;border-left:1px solid #ccd9d5;padding-left:15px;margin-left:5px}
.kicker{font-size:11px;letter-spacing:1.8px;font-weight:750;color:#08665e;margin:10px 0 4px}
[data-testid="stVerticalBlockBorderWrapper"]{background:white}
[data-testid="stBaseButton-primary"]{font-weight:600}
[data-testid="stTextArea"] textarea{line-height:1.6}
@media(max-width:650px){.stMainBlockContainer{padding:1.5rem 1rem}.brand small{display:none}}
</style>""", unsafe_allow_html=True)

SAMPLES = {
    "Spring balance": "Our 2026–27 semester Direct Loan covers fall and spring. The eligible annual maximum is $5,500 and full-time is 24 credits for the year. We paid $2,750 at 12 fall credits. The student then withdrew from six and registered for six in spring. Why does spring show zero?",
    "Ledger conflict": "CampusCore 26.3, 2026–27 semester Direct Loan. For the same loan and cutoff, the current posted net is $2,250, but the current trace uses $2,750. Can we verify the balance?",
    "Consulta en español": "Préstamo Directo no subsidiado, 2026–27, programa semestral. Para el año completo de otoño y primavera, la matrícula de tiempo completo equivale a 24 créditos. Tengo 10 créditos en otoño y 7 en primavera. ¿Qué porcentaje del límite anual se aplica?",
}
ss = st.session_state


def reset():
    ss.clear()
    ss.case_id = uuid4().hex[:8].upper()
    ss.history = []
    ss.revision = 0
    ss.result = None


if "case_id" not in ss:
    reset()


@st.cache_resource
def resources(fingerprint):
    engine = cached_retriever(fingerprint)
    return engine, workflow(engine)


def sample(name):
    ss.ticket = SAMPLES[name]
    ss.synthetic = True


def submit(question, reply=""):
    if not safe(question) or (reply and not safe(reply)):
        st.error("Remove identifiers, links or credentials. Use only a short fictional case.")
        return
    previous = ss.get("case")
    with st.spinner("Reading the case…"):
        try:
            if not all(provider_settings()):
                raise ProviderError()
            updated = review(question, previous, reply)
        except ProviderError:
            try:
                ss.result = dict(route="retrieval_only", hits=engine.search(
                    question, confirmed=[reply] if reply else []), steps=[], claims=[])
            except ValueError:
                st.error("Shorten the ticket to fit the retrieval model.")
                return
        except ValueError:
            st.error("Check the synthetic input and try again.")
            return
        else:
            ss.case = updated
            ss.result = None
            if previous and reply.strip().casefold().rstrip(".") in {
                    "no adjustment", "not adjusted", "sin ajuste", "no hubo ajuste"}:
                ss.result = graph.invoke(dict(question=question, case=updated))
    ss.question = question
    if not ss.history or ss.history[-1] != (reply or question):
        ss.history.append(reply or question)
    ss.revision += 1
    st.rerun()


def sources(hits):
    st.markdown("### Evidence")
    if not hits:
        st.caption("No sources retrieved for this route.")
    for i, h in enumerate(hits, 1):
        with st.expander(f"{i} · {h['title']}"):
            st.caption(h["source_id"] + (" · Synthetic CampusCore" if h["synthetic"] else " · Federal guidance summary"))
            st.text(h["text"])
            if h["url"]:
                st.link_button("Open federal source ↗", h["url"])
            st.caption(f"{h['section']} · {h['revision']} · {h['award_year']}")
            st.caption(h.get("lookup", "Hybrid") + " · " +
                       " / ".join(f"{k} #{v}" for k, v in h["ranks"].items()))
            for note in h["notes"]:
                st.caption(note)


def outcome(r):
    es = ss.get("case") and ss.case.language == "es"
    route = r["route"]
    if route == "retrieval_only":
        st.warning("Retrieval only · Model unavailable. No generated answer or decision.")
        return
    if route == "clarify":
        st.warning("Falta información" if es else "Clarification needed")
        st.write(r["message"])
        if r["code"] == "adjustment" and st.button("Sin ajuste" if es else "No adjustment"):
            submit(ss.question, "Sin ajuste" if es else "No adjustment")
        return
    if route == "escalate":
        st.error("Derivación simulada" if es else "Specialist handoff · simulated")
        st.write(r["message"])
        st.caption("Reason · " + r["code"])
        st.text(ss.question)
        c = ss.case
        for e in c.events:
            st.text(f"{e.term} · {e.evidence_span}")
        for key, val in [("Award year", c.award_year), ("Loan", c.loan_type),
                         ("Ledger", c.net_paid), ("Trace", c.trace_paid), ("Build", c.product_version)]:
            if val is not None:
                st.text(f"{key}: {val}")
        for conflict in c.conflicts:
            st.text(conflict)
        st.caption("No se ha enviado nada." if es else "Nothing has been sent.")
        return
    st.success("Borrador para revisar" if es else "Draft for review")
    for claim in r["claims"]:
        h = next(h for h in r["hits"] if h["source_id"] == claim.source_id)
        st.text(claim.text)
        st.caption(claim.source_id + (" · CampusCore (synthetic)" if h["synthetic"] else " · FSA"))
        with st.expander("Texto de apoyo" if es else "Supporting text"):
            st.text(lines(h)[claim.line - 1])
    if r["steps"]:
        st.markdown("#### Cálculo" if es else "#### Calculation")
        st.code("\n".join(r["steps"]), language=None)
    st.caption("No se verificó el sistema real. No es una decisión de ayuda." if es else
               "Live execution unverified. This is not an aid decision.")


def editor(c):
    facts = c.model_dump(mode="json")
    events = facts.pop("events")
    revision = ss.revision
    with st.form(f"facts-{revision}"):
        st.markdown("#### Timeline")
        st.caption("In effective order · blank means unknown. Scroll right for payment details.")
        fields = list(Event.model_fields)
        import pandas as pd
        frame = pd.DataFrame(events, columns=fields)
        for col in ("credits_before", "credits_after", "credits_removed"):
            frame[col] = frame[col].astype("Int64")
        edited = st.data_editor(frame, hide_index=True, num_rows="dynamic",
            column_config={
                "term": st.column_config.SelectboxColumn("Term", options=["fall","spring","other"], required=True),
                "event_type": st.column_config.SelectboxColumn("Event", options=list(
                    Event.model_json_schema()["properties"]["event_type"]["enum"]), required=True),
                "posting_status": st.column_config.SelectboxColumn("Status", options=["posted","pending","scheduled"]),
                "effective_date": "Date (YYYY-MM-DD)", "evidence_span": "Source text",
                "credits_before": "Before", "credits_after": "After", "credits_removed": "Dropped",
            }, key=f"events-{revision}")
        st.markdown("#### Confirmed facts")
        if c.structured:
            with st.expander("Additional observations & separate files", expanded=bool(c.comparisons)):
                st.json({"observations": c.details, "other_files": c.comparisons})
                st.caption("Use a follow-up to correct additional observations or another file.")
        cols = st.columns(3)
        for i, (field, label) in enumerate([
                ("award_year","Award year"), ("loan_type","Loan type"), ("loan_period","Loan period"),
                ("full_time","Full-time credits / year"), ("eligible_maximum","Annual maximum ($)"),
                ("requested_amount","Requested ($)"), ("adjusted","Fall adjusted?"),
                ("net_paid","Net posted ($)"), ("trace_paid","Trace used ($)")]):
            with cols[i%3]:
                if field == "adjusted":
                    facts[field] = tri(label, facts[field])
                else:
                    val = facts[field]
                    facts[field] = st.text_input(label, "" if val is None else str(val),
                                                placeholder="Unknown").strip() or None
        with st.expander("More facts & scope"):
            for field in ("calendar", "academic_year", "product_version", "reported_result"):
                facts[field] = st.text_input(field.replace("_"," ").title(), facts[field] or "") or None
            for field in ("standard_proration", "continued_enrollment"):
                facts[field] = tri(field.replace("_"," ").title(), facts[field])
            intents = Case.model_json_schema()["properties"]["intent"]["enum"]
            facts["intent"] = st.selectbox("Question type", intents, index=intents.index(c.intent))
            facts["unavailable"] = st.checkbox("Essential fact cannot be supplied", c.unavailable)
            if c.conflicts:
                st.text("\n".join(c.conflicts))
        if st.form_submit_button("Confirm & investigate", type="primary", width="stretch"):
            try:
                facts["events"] = edited.astype(object).where(edited.notna(), None).to_dict("records")
                updated = Case.model_validate(facts)
                with st.spinner("Checking sources and calculations…"):
                    result = graph.invoke({"case": updated, "question": ss.question})
            except (ValidationError, ValueError):
                ss.result = None
                st.error("Check dates, credits, amounts and source text. Remove any personal details.")
                return
            ss.case, ss.result = updated, result
            ss.revision += 1
            st.rerun()


def qa_panel(case):
    st.divider()
    st.subheader("Regression scenarios")
    specs = inventory(engine)
    st.caption(f"One change at a time · {len(specs)} CampusCore specifications · not executed")
    if st.button("Generate QA scenarios", icon=":material/science:"):
        ss.qa_revision = ss.revision
    if ss.get("qa_revision") != ss.revision:
        return
    items = scenarios(case, engine)
    st.caption("Candidate tests only. Related specifications are not proof of coverage or a gap.")
    if not items:
        st.info("No supported variation for these facts. Review the inventory below.")
    for item in items:
        with st.expander(item["title"]):
            st.write("**Change:** " + item["change"])
            st.write("**Check:** " + item["expectation"])
            if item["steps"]:
                st.code("\n".join(item["steps"]), language=None)
            st.caption("Basis · " + item["source"])
            st.write("**Potential gap to review**")
            st.text(item["difference"])
            st.caption("Related: " + (", ".join(item["related"]) or "No listed match"))
    with st.expander("Inspect test inventory"):
        for row in specs.values():
            st.text(row["text"])


def tri(label, value):
    return st.selectbox(label, [None, True, False], index=[None, True, False].index(value),
                        format_func=lambda x: {None:"Unknown",True:"Yes",False:"No"}[x])


left, right = st.columns([5,1])
with left:
    st.markdown("""<div class="brand"><svg width="35" height="35" viewBox="0 0 36 36">
    <rect width="36" height="36" rx="10" fill="#08665e"/><circle cx="16" cy="16" r="8" fill="none"
    stroke="white" stroke-width="2.6"/><path d="M22 22L28 28M12 16H20M16 12V20"
    stroke="#bdf5c9" stroke-linecap="round" stroke-width="2.6"/></svg>AidLens
    <small>Financial aid support</small></div>""", unsafe_allow_html=True)
with right:
    st.button("New case", icon=":material/add:", on_click=reset, width="stretch")
st.divider()
engine, graph = resources(corpus()[0])
if not ss.history:
    st.markdown('<div class="kicker">DIRECT LOANS &nbsp; / &nbsp; 2026–27</div>', unsafe_allow_html=True)
    st.title("Investigate a support ticket")
    st.write("Reconstruct enrollment changes, check the math and review the supporting evidence.")
    main, side = st.columns([2,1], gap="large")
    with main, st.container(border=True):
        st.subheader("Case details")
        st.text_area("Synthetic ticket", key="ticket", height=205, label_visibility="collapsed",
                     placeholder="Paste a fictional ticket in English or Spanish. Include the loan period, credits and payment history if known…")
        st.checkbox("This is synthetic data with no personal identifiers.", key="synthetic")
        st.caption("The ticket and relevant excerpts may be sent to OpenRouter. No live systems are connected.")
        if st.button("Review timeline", type="primary", icon=":material/arrow_forward:",
                     disabled=not ss.synthetic or not ss.ticket.strip(), width="stretch"):
            submit(ss.ticket.strip())
    with side:
        st.subheader("Try a sample")
        for name, icon in zip(SAMPLES, ["payments","difference","translate"]):
            st.button(name, icon=f":material/{icon}:", on_click=sample, args=(name,), width="stretch")
        st.divider()
        st.caption("EVIDENCE LIBRARY")
        st.write(f"**{len(engine.rows)} indexed passages**")
        st.caption("Federal guidance summaries and fictional CampusCore records · English / Español")
else:
    st.caption("CASE  /  " + ss.case_id + "    ·    SYNTHETIC ONLY")
    left, right = st.columns([1.35,1], gap="large")
    with left:
        with st.expander("Ticket & follow-ups", expanded=not ss.result):
            for text in ss.history:
                st.text(text)
        if "case" in ss and ss.result:
            c = ss.case
            st.markdown("#### Reviewed timeline")
            for i, event in enumerate(c.events, 1):
                st.caption(f"{i:02}  ·  {event.term.upper()}  /  {event.event_type.replace('_',' ').upper()}")
                st.text(event.evidence_span)
            if not c.events:
                st.caption("No dated enrollment events supplied.")
            with st.expander("Reviewed fields"):
                st.json(c.model_dump(mode="json"), expanded=False)
            if st.button("Edit timeline & facts"):
                ss.result = None
                ss.revision += 1
                st.rerun()
            if not c.comparisons and ss.result["route"] != "retrieval_only" and c.intent != "unsupported":
                qa_panel(c)
        elif "case" in ss:
            with st.container(border=True):
                editor(ss.case)
    with right:
        if ss.result:
            outcome(ss.result)
            sources(ss.result["hits"])
        else:
            st.subheader("Review the timeline")
            st.write("Check the extracted facts on the left. Confirm them to search for evidence and draft a response.")
        if ss.result and ss.result["route"] == "retrieval_only" and st.button("Try again"):
            submit(ss.question, ss.history[-1] if len(ss.history) > 1 else "")
    if "case" in ss and ss.result:
        if reply := st.chat_input("Add a synthetic follow-up or correction · no personal data"):
            submit(ss.question, reply)
