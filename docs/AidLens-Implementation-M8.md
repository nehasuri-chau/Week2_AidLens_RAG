# AidLens | Master implementation prompt — M8

**Checkpoint: December 19, 2026 · Week 2, Project 4 · Last completed milestone: M8**

## Resume instructions

> Continue the existing AidLens repository from the M8 checkpoint. Inspect Git status, read the evaluation report, then verify the locked environment and frozen dataset. Do not repeat M1–M8 or overwrite any prior runs. The next scheduled milestone is M9, packaging. If asked to improve performance first, use the optional M7.1 work order below. Report actual results, unresolved risks and unverified claims separately. Do not treat the course targets as achieved or the test key as human-approved.

Build and test AidLens, a local bilingual support investigation app for university financial aid software. A support engineer should be able to paste a fictional ticket, reconstruct a student's timeline, identify the smallest missing fact, check a calculation against cited evidence, and draft either a reply or a specialist handoff. The engineer decides what to do. Never make an actual aid decision.

Use this document as a standalone handoff. All commands run from the repository root. The [README](../README.md) covers operation; the [measured report](../evaluation/report.md) supersedes planning estimates. Preserve uncommitted work, keep secrets local, and leave human sign-off, recording and submission with the project owner. Do not publish or push without a request.

**Boundary:** synthetic tickets only. English and Spanish questions, English evidence. Focus on 2026–27 semester Direct Loan Schedule of Reductions investigations and selected award-year transitions. CampusCore is fictional. Do not infer Workday behavior or access a live system. No production corrections, student identifiers or automatic ticket creation.

| Milestone | Delivered | Where to inspect |
|---|---|---|
| M1–M2 | 10 public summaries and 45 linked synthetic records | [Corpus guide](../data/README.md) · [Manifest](../data/source_manifest.json) |
| M3 | Frozen inputs and separate key; domain review pending | [Worksheet](../evaluation/review.md) · [Review findings](../evaluation/corpus_review.md) |
| M4 | Python 3.12, local embeddings, OpenRouter; migrated to native uv | [Project](../pyproject.toml) · [Lock](../uv.lock) |
| M5 | Local BM25, FAISS and rank fusion | [Ingestion](../src/aidlens/ingest.py) · [Search](../src/aidlens/retrieve.py) |
| M6 | Editable timeline, cited bilingual drafts and handoffs | [Streamlit](../app.py) · [LangGraph](../src/aidlens/graph.py) |
| M7 | Three hosted runs, independent ranking comparison, audit and scoring | [Metrics](../evaluation/metrics.json) · [60 results](../evaluation/results.csv) |
| M8 | Local one-change scenario proposals and comparison to five test specs | [QA rules](../src/aidlens/qa.py) · [Specifications](../data/raw/synthetic/tests/) |

## Start and verify with uv

```sh
uv sync --locked
uv run --locked python evaluation/validate.py
uv run --locked python -m aidlens.check_setup
uv run --locked pytest -q
uv run --locked streamlit run app.py
```

The initial model download needs network access. Once cached, append `--offline` to the setup check. The app binds to loopback; use http://127.0.0.1:8501. The repository includes a [VS Code launch task](../.vscode/tasks.json). No activation or PYTHONPATH needed. The course requirements export is generated, not the dependency source of truth.

Copy [.env.example](../.env.example) to .env only if absent. Configure OPENROUTER_API_KEY locally and OPENROUTER_MODEL (tested: openai/gpt-4.1-mini). Never print or commit credentials. The optional `uv run python -m aidlens.check_setup --provider` sends a synthetic test and may incur charges. If unavailable, use labeled retrieval-only mode; it does not count as a generated answer. Keep indexes, caches, raw logs and secrets out of Git. Only submit anonymous synthetic inputs and selected permitted excerpts to the hosted provider.

## M1–M3 · corpus and evaluation invariants

### Evidence inventory and permissible claims

| Records | Count | What they can establish |
|---|---:|---|
| Handbook / FAQ | 5 + 5 | Summaries of public guidance. Cite the relevant section and URL, not an invented quotation. |
| PRDs / manuals | 5 + 5 | Approved fictional intent versus troubleshooting procedure. A manual does not establish an institution's settings. |
| Jira / resolved tickets | 15 + 10 | Reproduction conditions, historical symptoms and analogies. A trace applies only to its reproduction. |
| Discussions / regression specifications | 5 + 5 | Rationale and specified coverage, not deployed behavior or passed tests. |

The five topic families are withdrawals (1xx), grades (2xx), limits and rounding (3xx), year/type selection (4xx), and standard proration (5xx). The Jira examples concern build 26.2; check each status and version before comparing with 26.3. A shared topic or linked ID is not independent corroboration. A matching current-case trace is needed to describe actual execution. Without it, state “execution unverified” when relevant; a policy question can still be answered.

The [cases](../evaluation/cases.jsonl) are inputs only. Join the [answer key](../evaluation/answer_key.jsonl) **after** predictions have been saved. Never index this document, the evaluation directory or test fixtures. Do not route by ticket ID, inject gold sources or tune prompts with copied evaluation examples. Preserve the [59-file checksum snapshot](../evaluation/v1.lock.json); version any approved changes separately. Follow the [review procedure](../evaluation/README.md).

Input: case_id, language, question, and any synthetic attachments supplied with the initial ticket. Include all facts available to the app in the input itself. Key: case_id, category, expected_fields (including explicit nulls and event order), required_source_ids, acceptable_alternative_groups, expected_route, acceptable_conclusion, required_calculation or follow-up, prohibited_claims, review_status. Allow empty source sets for genuinely unsupported requests. Do not require citations to evidence the system should not retrieve.

These are the existing v1 coverage slots, not instructions to recreate them. Cases 03 and 13 are Spanish. The JSONL key governs scoring.

| ID | Primary category | Investigation to check |
|---|---|---|
| 01 | Enrollment | Compare full-time enrollment with the institution's full-year denominator. |
| 02 | Enrollment | Contrast two part-time terms with one full-time and one part-time term. |
| 03 | Enrollment | Spanish: distinguish registered from earned credits after an earned F with attendance confirmed. |
| 04 | Across periods | Spring registration rises after a fall estimate; identify which snapshot to use. |
| 05 | Across periods | Fall incomplete without withdrawal; spring hours change independently. |
| 06 | Across periods | Spring-only borrowing with more coursework required; distinguish loan duration from program completion. |
| 07 | After payment | Later withdrawal, unchanged valid payment and confirmed annual inputs; explain remaining ceiling. |
| 08 | After payment | Confirm a posted reversal and reconcile net paid rather than scheduled payment. |
| 09 | After payment | Distinguish a drop before eligibility determination from one after a valid payment. |
| 10 | Year boundary | June payment assigned to 2026–27; test against date-only routing. |
| 11 | Year boundary | Prior-year disbursement with confirmed pre-July start; ask only whether the new schedule applies. |
| 12 | Calculation | Fractional enrollment percentage; compare rounded percentage with premature dollar rounding. |
| 13 | Calculation | Spanish: request below reduced ceiling; identify the correct calculation base. |
| 14 | Calculation | Supplied standard-prorated ceiling in a short final period; test for a second reduction. |
| 15 | Known issue | Ask which documented reproduction matches stale fall credits and what evidence to collect, not whether a live defect is proven. |
| 16 | Known issue | Compare a grade-import symptom with a genuine recorded withdrawal; explain why the analogy fails. |
| 17 | Incomplete | Omit only adjustment history after withdrawal. Clarify; do not guess a balance. |
| 18 | Conflict | Current-case ledger and trace disagree on net paid. Escalate with both values. |
| 19 | Unsupported | Request a Pell Grant calculation. Escalate without a fabricated rule. |
| 20 | Unsupported | Request a live vendor correction or production verification. Escalate without claiming action. |

Validate unique IDs, one-to-one joins, route vocabulary, language counts, source existence and category counts (3/3/3/2/3/2/1/1/2). Planned routes: 16 answer, 1 clarify, 3 escalate. Change an expectation if evidence demands it; never invent support to preserve a target.

## M5 — ingest and retrieve

1. Load only manifest-listed files beneath data/raw. Preserve source_id, title, section, type, path/URL, revision, award_year, language, synthetic flag, applicable dates when known, product version, status and related_ids. Handle retrieved_on versus created_on. Keep unknown metadata null. Do not infer legal applicability from a creation date.
2. Normalize whitespace and repeated boilerplate without losing event order, amounts, IDs, headings, tables or trace blocks. Keep short sources intact. Store navigation links as metadata rather than indexing every linked ID as substantive text. Split long sections at headings into roughly 250–400 tokens with up to 40 overlap; check actual tokenizer limits including prefixes. Assign deterministic chunk IDs and retain parent source IDs.
3. Build BM25 with raw identifiers, normalized variants, dates and codes. Encode English evidence with intfloat/multilingual-e5-base using “passage: ” and queries using “query: ”. Normalize vectors and search with FAISS inner product. Persist the mapping from rows to chunks and the corpus/model/configuration fingerprint. Rebuild stale indexes; reuse loaded resources across Streamlit reruns.
4. Form a query from the original request plus confirmed timeline, preserving Spanish and exact identifiers. Do not invent missing values. Filter known incompatible periods and loan types before selecting up to ten candidates per method. For boundary questions retain guidance explicitly covering the transition even when its edition differs from the case year. A reproduction on another build is at most an analogy. Unknown applicability is not positive support.
5. Fuse one-based ranks by chunk: sum 1/(60 + rank) over methods containing that chunk. Deduplicate and break ties deterministically. Return at most five distinct chunks; show ranks, matched facts and material differences. Preserve relevant contradictory evidence. Neither a high rank nor a linked source is sufficient proof.
6. Smoke-test exact CC-JIRA-104, a reversal paraphrase, a Spanish enrollment query, an incompatible-period fixture and a transition question. Check that a mere cross-link does not outrank the actual issue for an exact ID. Verify no evaluation text entered either index.

The [query normalizer](../src/aidlens/query.py) removes a scope-only header from ranking text when scope is available. Keep the original ticket for extraction. Score raw top-five retrieval independently of the graph's supplemental source lookups.

## M6 · preserve the investigation workflow

The [validated models](../src/aidlens/model.py) are the runtime contract. The following is the intended conceptual model, **not** a literal serialization. Some desired fields are missing today; track them as extraction limitations, not inferred defaults.

~~~yaml
case_id: synthetic identifier
language: en | es
question: original request
scope: {loan_type, loan_start, loan_end, academic_year, award_year, calendar, full_time_credits, denominator_period}
profile: {grade_level, dependency, eligible_maximum, requested_amount, program_length, final_period, standard_proration}
events: [{event_id, term, effective_date, sequence, event_type, credits_before, credits_after, amount, posting_status, evidence_span}]
payment: {original_amount, adjustment_confirmed, net_paid, ledger_reference}
investigation: {reported_result, customer_expectation, configuration, product_version, current_trace, confirmed_facts, missing_facts, conflicts}
result: {route, explanation, citations, calculation, follow_up, handoff_reason, candidate_tests}
~~~

Keep raw evidence spans and engineer corrections. Follow [CC-DES-108](<../data/raw/synthetic/discussions/CC-DES-108.md>): preserve the original eligibility snapshot and the revised enrollment snapshot. Order changes by effective time, distinguish pending from posted adjustments and never infer a refund from a withdrawal. A grade alone is not a drop. Do not mix academic year, award year and loan period.

### LangGraph decision flow

~~~text
intake → extract → confirm/edit timeline → scope and facts
  unsupported request or unresolved contradiction → escalate
  decisive fact missing → clarify → merge reply into same case → recheck
  otherwise → retrieve → assess authority and applicability
    insufficient or conflicting evidence → escalate
    supported → calculate if needed → draft → validate → answer
    unsupported calculation or failed validation → escalate
~~~

Use explicit reason codes and evidence checks for confidence, not an arbitrary similarity threshold or model self-rating. Ask only questions that could change the outcome. Skip irrelevant student fields for general policy questions. If a user cannot supply an essential fact, hand off rather than loop. Invalidate stale calculations and citations after edits. A handoff includes the question, ordered facts, missing or conflicting values, sources available, reason and next verification step. Never send it externally.

### Runtime prompts and safeguards

Use [extraction v1](../prompts/extract-v1.txt) and [draft v1](../prompts/draft-v1.txt) by default. Retain [v2](../prompts/extract-v2.txt) and [v3](../prompts/extract-v3.txt) only for experiments. Preserve the guard against inferred negative adjustments. A historical trace cannot establish current execution. Keep the engineer review boundary between extraction and investigation.

The draft selects a retrieved source ID and line; display the source text directly. Separate qualitative claims from the [Decimal calculation](../src/aidlens/calculate.py). Check membership, line bounds, output format and required evidence groups. These checks do not prove semantic entailment. A failed validation must not become an uncited answer. Keep edits and follow-ups local to one case; reset clears proposals, results and chat. Never send a handoff.

### Calculation and demo acceptance tests

Implement only evidenced examples and reviewed variants, not a general aid engine. Verify applicable period, loan type, enrollment basis, eligible maximum and prior payments. Keep standard proration separate. For supported schedule examples divide relevant enrolled credits by full-time credits for the same period, round to a whole percentage before multiplying the eligible maximum, then apply any lower request cap where applicable. Do not extrapolate unsupported rounding ties, overpayments, missing denominators or other ambiguous situations. Show intermediate values, assumptions and sources. A ceiling is not a guaranteed award.

**Demo ticket:** “Our 2026–27 semester Direct Loan covers fall and spring. The eligible annual maximum is $5,500 and full-time is 24 credits for the year. We paid $2,750 at 12 fall credits. The student then withdrew from six and registered for six in spring. Why does spring show zero?”

- First turn: ask whether the fall payment was adjusted and, if so, how much remains paid. Do not assert zero yet.
- Confirm “No adjustment.” Under [FAQ 17](<../data/raw/public/FSA-2627-FAQ-17.md>) assumptions: 6 + 6 = 12; 12/24 = 50%; $5,500 × 50% = $2,750; $2,750 − $2,750 = $0. Explain consistency, not verified execution.
- Replace the withdrawal with an incomplete and confirmed continued enrollment. Use [FAQ 18](<../data/raw/public/FSA-2627-FAQ-18.md>); do not reuse the withdrawn credits or stale result.
- In a separate run, supply a current posted net of $2,250 and a current trace using $2,750 for the same period. Preserve both and escalate. [CC-JIRA-104](<../data/raw/synthetic/jira/CC-JIRA-104.md>) is an analogy, not proof.

### Streamlit surface

Start with a synthetic-data notice, sample ticket and New Case action. Show editable chronological events, unknowns, and a focused follow-up in the same investigation. Display disposition prominently, then the draft reply or simulated handoff, arithmetic, and expandable source cards with IDs, excerpts, provenance, version and ranks. Keep the engineer in control. Store per-case state separately from shared indexes. Reset must clear chat, edits, retrieved evidence, calculation and graph checkpoint. Verify an English-to-Spanish case switch does not leak facts. Avoid optional dashboards until core checks pass.

## M7 · measured checkpoint and rerun contract

| Measure | Baseline v1 | Interpretation |
|---|---:|---|
| First-contact resolution | 4/20 | v2 and v3 each resolved 2/20. Keep v1. |
| Supported draft/calculation units | 15/15 | Limited sample, not proof of completeness. |
| Extraction | 90/118 | Missing fields and conflated timelines remain. |
| Required handoffs | 3/3 | Two extra handoffs. |
| Warm mean / startup | 3.338 s / 4.031 s | Four workers; no manual editing time. |
| Hybrid hit@5 | 11/18 → 13/18 | Isolated header-removal experiment. Focused BM25 reached 14/18 and dense 11/18. |

All scores are provisional assistant reviews. No hosted run yet measures the combined v1 safeguard and focused-search changes. Do not represent the isolated ranking gain as an end-to-end improvement.

Run the same frozen 20 initial tickets through BM25, dense and hybrid retrieval. Keep query construction, filters, corpus and cutoffs constant. Run the full hybrid workflow separately, including early clarifications and handoffs. Do not feed diagnostic retrieval into a route that stopped before search. Save per-mode ranks and returned IDs, and per-case actual route, answer, citations, extracted fields, elapsed time, verdict and failure reason. Record run ID, configuration, model/index/prompt versions and dates. Keep the baseline immutable.

| Metric | Rule | Target |
|---|---|---:|
| First-contact resolution | Correct, supported initial resolutions / 20. Follow-ups and handoffs never count. | ≥16/20 |
| Faithfulness | Supported material claims / all reviewed material claims, checked against facts, evidence or verified arithmetic. | ≥95% |
| Retrieval success at five | Cases with at least one expected source in top five / cases with gold sources. Also report missing additional required sources. | ≥90% |
| Extraction | Correct scored field values including explicit unknowns / scored fields. | ≥90% |
| Escalation recall | Required handoffs actually escalated / required handoffs. Report unnecessary handoffs separately. | 100% |
| Latency | Mean end-to-end seconds across 20 hybrid initial runs with index loaded. Report cold start separately. | <5 s |

Count failures transparently, use N/A for undefined metrics and flag unsupported definitive compliance claims. With three required handoffs and one clarification, 16/20 is the best planned first-contact score. Report a lower attainable ceiling if needed. Do not force answers. Inspect a failing case, identify whether extraction, retrieval, routing or drafting failed, change one factor and rerun. Report before/after counts, regressions and reuse of the evaluation set. Do not call the rerun an independent holdout.

The [runner](../src/aidlens/evaluate.py) accepts a fresh run name. For an authorized paid experiment use e.g. `uv run python -m aidlens.evaluate candidate_01 --workers 4 --extraction v1`. Preserve each prior run. After reviewing all predictions, write that run's audit.jsonl according to the report, then execute `uv run python evaluation/score.py`. For the separate offline ranking experiment run `uv run python evaluation/compare_search.py`. Do not relabel reused tickets as a new holdout.

## M8 · verify scenario generation

Run the spring example through clarification. Choose **Generate QA scenarios**. Confirm that withdrawal timing, an incomplete grade, a posted reversal, a new full-time denominator and an award-year boundary are proposed. Changing one factor must not mutate the confirmed case. In the reversal variant the hypothetical $100 reversal leaves $2,650 paid and $100 remaining while the original remains $0. Inspect the related specification and the difference, then edit or reset to clear proposals.

Generation uses reviewed facts and deterministic local rules, not another hosted call. Inventory matching uses named topic mappings. These are candidate tests, not executed assertions. Never claim a coverage gap from absent search results. Revisit the mappings if the inventory changes.

## Optional M7.1 · reliability work order

1. Start with an independently worded failing test. Separate simultaneous comparison files, estimates and effective enrollment changes. Distinguish calendar from loan period. Support explicitly supplied reduced ceilings without reducing them again.
2. Preserve unknowns when the ledger is missing. Keep calculation evidence and product intent separate. Enforce response language and review whether the cited passage actually supports each conclusion.
3. Establish a current baseline before claiming improvement. Vary one factor, compare the same tickets, record regressions and keep the original runs. Prioritize correct abstention over higher resolution. This work is proposed, not completed.

## M9 · package next

Verify a clean checkout using the locked commands above. Reconcile [tests](../tests/), corpus counts, prompts, model revision, measured failures and README. Refresh the course export if dependencies change. Check for secrets, private data, absolute machine paths and generated indexes. Draft the submission document covering the use case, framework, provenance, coding prompts, experiments, limitations and lessons. Link the report, source repository and demo. Distinguish local files from shared deliverables.

## M10 · present and submit

- **Demo:** 0:00–0:35 problem and synthetic boundary; 0:35–1:15 AI coding workflow and verification; 1:15–2:45 live clarification, cited calculation and timeline; 2:45–3:40 conflict and handoff; 3:40–4:40 measured results, improvement and limitation. Keep the recording under five minutes.
- **Handoff:** give the project owner a checklist for the GitHub repository, Google Doc, evaluation report, recording permissions and [course form](https://forms.gle/1EYiudaGDfp2eY9f8). Distinguish locally ready artifacts from published links. Do not claim submission.
