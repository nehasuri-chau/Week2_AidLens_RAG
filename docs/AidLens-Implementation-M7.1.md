# AidLens implementation spec — M7.1 reliability follow-up

## Benchmark v2 — current result

One ticket was retired and replaced **before testing** with a new Spanish two-term enrollment question (AL-21). The [v2 lock](../evaluation/v2.lock.json) covers 20 questions, their separate answer key, the worksheet, the manifest and all 55 records. The new test was answered in Spanish: (12 + 9) / 30 = 70%. The hosted run used the same 16-answer, one-clarification and three-escalation contract.

| Metric | V2 observation | Goal |
|---|---:|---:|
| First-contact resolution | 16/20 (80%) | ≥80% |
| Supported claims and displayed steps | 50/50 | ≥95% |
| Required fields recovered | 116/116 | ≥90% |
| Hybrid hit at five | 18/18 | ≥90% |
| Required escalations | 3/3, no extra handoffs | 100% |
| Mean warm time | 2.835 s | <5 s |

**Why 75% became 80%.** The final v1 run passed 15 of 20 on first contact. On the same 19 retained inputs, both versions resolved 15. The new ticket contributes the additional resolution. This is a benchmark change, not evidence of a five-point gain on identical inputs. The v1 4/20 to 15/20 improvement is a separate historical comparison. Historical aggregates are preserved but the retired row is excluded from archived case details. No historical scores are rewritten.

The first v2 run used GPT-4.1 Mini through OpenRouter, four workers and no human corrections. Startup was 3.456 seconds separately. Assistant review of the [predictions](../evaluation/runs/v2_first/predictions.jsonl) is provisional. Only stated claims and displayed steps count toward faithfulness; omitted or extra facts may escape field recall. For example, an award-year string in a raw amount field on AL-10 was not a valid amount and was not used in the answer. A hit means at least one expected source, not every required source: BM25 found 18/18 with 14 complete, dense 17/18 with 11 complete, hybrid 18/18 with 11 complete. Results are development observations, not independent validation.


This is a follow-up to the [M8 checkpoint](AidLens-Implementation-M8.md), not a rollback to M7. Preserve the M8 QA panel and the native uv workflow. The [evaluation report](../evaluation/report.md) contains the observations and limitations. This spec describes what was implemented and how to verify it.

## Goal and boundary

Support engineers need a grounded investigation, not a plausible balance. Improve initial resolution without forcing an answer, hiding a conflict or using the scoring key for routing. Support selected 2026–27 semester Direct Loan questions in English and Spanish. Use fictional data. Never send a ticket to a real specialist, issue an award or imply live system verification.

## Failure → requirement → implementation

| Observed failure | Behavioral requirement | Change |
|---|---|---|
| A calendar label displaced the loan period. Two files became a single contradiction. | Keep scope, estimates and actual events separate. Compare files independently. | [v4 extraction](../prompts/extract-v4.txt) returns sparse observations per file. [Intake](../src/aidlens/intake.py) converts them to typed events; [reconciliation](../src/aidlens/reconcile.py) checks explicit wording, dates, quantities and changes. |
| Missing payment history became a negative answer. | Distinguish zero, unknown, pending, posted and unchanged. | Require explicit confirmation. Ask for the net posted amount where necessary. If the user cannot supply it, hand off rather than repeat the question. |
| Search retrieved a nearby example instead of a governing rule. | Improve search independently of forced citations. | [Query processing](../src/aidlens/query.py) removes scope-only headers and expands bilingual terminology without inserting expected IDs. Both BM25 and E5/FAISS see the same text. Preserve exact ID lookups. |
| Generated prose said zero when Python showed a positive balance. | Compute once, and never ask a model to restate the number independently. | [Calculation](../src/aidlens/calculate.py) separates annual maximum, supplied revised cap and request. [Grounding](../src/aidlens/grounding.py) renders calculation conclusions in the case language from checked steps and retrieved source lines. |
| An example was mistaken for the current product trace. | Distinguish design, analogy and direct execution. | [Workflow](../src/aidlens/graph.py) adds only eligible evidence, checks required groups, and keeps supplemental lookups visibly separate. Selected issue comparisons and short-period decisions use constrained wording tied to retrieved passages. |
| Replies ignored the requested language or cited an unsupported line. | Reject unverified drafts. | Use [draft v2](../prompts/draft-v2.txt) for remaining explanatory questions. Verify source membership, line bounds, output language cues and numeric references. Escalate on failure. Semantic review is still required. |

## Runtime contract

1. Validate synthetic input before extraction. A hosted call produces observations, not an award decision. Review all events and the additional file details in Streamlit. Follow-ups can correct extracted information. Keep the original question for generation.
2. Refuse unsupported operations through a simulated handoff. Reconcile only observations belonging to the same case. Missing adjustment evidence must not silently become a zero adjustment. Scope checks take priority over retrieval.
3. Compute only supported examples. For separate comparison files calculate each independently. For an already reduced limit subtract posted net amounts directly. For a borrower request apply the percentage to the eligible maximum first. Do not apply the schedule again when standard proration already counted the hours.
4. Search the manifest-only corpus. Log the unassisted top five separately from any authority lookup. Use a retrieved passage only if its revision, evidence type and case applicability support the operation. Never use an unrelated citation to meet a quota.
5. Show the claim, the actual retrieved line and the checked steps together. A worked example establishes a method; its dollar amounts do not become case facts. Other-build Jira traces remain analogies. Changing the case must invalidate earlier results and QA suggestions.

## Verification and measurement

From the repository root:

~~~sh
uv sync --locked
uv run --locked python evaluation/validate.py
uv run --locked pytest -q
uv run --locked python evaluation/score.py
uv run --locked streamlit run app.py
~~~

The [regression tests](../tests/test_reliability.py) use independent examples, including different enrollment patterns, changed amounts, conflicting context, unsupported scope, Spanish requests and wrong-language drafts. Run the model setup check once on a fresh machine as in the [README](../README.md).

For a new paid benchmark use a unique name, for example `uv run --locked python -m aidlens.evaluate next_trial --workers 4 --extraction v4`. Record predictions before opening the answer key. Review each claim, step, missing field, citation, language and route, then add a separate audit file before scoring. Do not rewrite historical runs. Passing a case requires the correct conclusion, required citations and no unsupported material statement. A correct clarification or escalation is not a first-contact resolution.

Targets: 16/20 resolved, ≥95% supported units, ≥90% top-five hits, ≥90% expected fields, all required handoffs and under five seconds mean warm latency. Retain the earlier M7 baseline and every intervening run. Report improvements and regressions; a repeated development set is not an independent holdout. A 100% hit rate means at least one expected source per eligible query, not full coverage. Field recall does not penalize extra facts.

## Risks and next work

The terminology, temporal rules and templates were refined after inspecting failures. They may not transfer to unfamiliar phrasing, more complex calendars or new policies. Do not claim a production accuracy rate. Next, collect unseen independently authored examples, have a domain reviewer check the annotations, measure extra or invented fields separately, and test multilingual corrections and conflicting evidence across multiple runs.

## Historical M7.1 results (v1)

The historical M7 baseline was **4/20**. The fresh pre-change run resolved **3/20** with 14 of 16 supported units. The last three hosted runs each resolved **15/20 (75%)**, one ticket below the 80% goal. They missed different details. Review [historical metrics](../evaluation/history-v1.json) and [scoring notes](../evaluation/report.md), not just the aggregate.

| Run folder | Change or finding | Resolved | Supported units | Expected fields | Required escalations | Extra handoffs | Warm mean |
|---|---|---:|---:|---:|---:|---:|---:|
| m71_before | New pre-change observation. Prose contradicted a correct $1,375 calculation. | 3/20 | 14/16 | 89/118 | 3/3 | 3 | 3.772 s |
| m71_after | Structured observations, expanded search and constrained arithmetic. Out-of-scope Pell response still slipped through. | 5/20 | 16/17 | 95/118 | 2/3 | 8 | 3.294 s |
| m71_checked | Added scope, timing and bilingual checks. Confused a starting maximum with a revised ceiling. | 8/20 | 38/44 | 114/118 | 3/3 | 2 | 3.810 s |
| m71_release | Corrected monetary roles, comparison logic and anchored wording. Failed AL-05 on ambiguous arithmetic notation. | 15/20 | 49/50 | 118/118 | 3/3 | 0 | 3.252 s |
| m71_verify | Corrected notation. Duplicate fall snapshot suppressed the annual total and the draft used a per-term ratio. | 15/20 | 48/49 | 118/118 | 3/3 | 0 | 2.984 s |
| m71_final | Used one current value per term. AL-05 passed; one retired case produced an unnecessary handoff. | 15/20 | 47/47 | 118/118 | 3/3 | 1 | 2.998 s |

The final run's 15 answers, one clarification and four escalations gave 19/20 expected routes. The 47 supported units include displayed case facts and calculation steps, not just generated prose. This is **project-defined faithfulness**, not independent citation entailment. Field recall counts required values, including aliases, derived event differences and nulls. It does not penalize extra observations (for instance a term in a date field). The 118/118 figure is not perfect extraction precision. Audits were performed by the coding assistant after predictions, not signed off by the domain owner.

**Search before supplemental lookups.** Among 18 cases with gold sources, original hybrid hit@5 was 11/18, focused-header search 13/18, and expanded hybrid 18/18. All required sources were present for only 12/18 with expanded hybrid. Expanded BM25 achieved 18/18 any and 15/18 all; dense 17/18 and 12/18. Do not claim a hybrid win. The same questions informed the vocabulary, rules and templates; generalization is unknown.


**Demo cue:** Contrast the original, improved and revised benchmarks. The score on the 19 shared cases did not change in the last comparison.
