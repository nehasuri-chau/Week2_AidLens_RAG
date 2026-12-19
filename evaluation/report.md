# AidLens evaluation • 19 December 2026

**The baseline resolved 4 of 20 initial tickets under the strict answer key.** All three required handoffs were made, but two other cases were unnecessarily escalated. This prototype is not ready for unattended decisions. The strongest measured search change was removing generic scope headers before ranking. Two extraction prompt experiments failed to improve resolution and are not the default.

## End-to-end results

Each column represents a complete hosted run on the same 20 synthetic tickets. The model was openai/gpt-4.1-mini through OpenRouter. Input language was English for 18 and Spanish for two. No engineer corrected the extracted timeline between stages.

| Metric | Target | Baseline · v1 | Expanded · v2 | Compact · v3 |
|---|---:|---:|---:|---:|
| First-contact resolution | ≥16/20 | 4/20 (20%) | 2/20 (10%) | 2/20 (10%) |
| Supported units in drafts and arithmetic | ≥95% | 15/15 (100%) | 5/6 (83.3%) | 30/36 (83.3%) |
| Correct scored fields | ≥90% | 90/118 (76.3%) | 94/118 (79.7%) | 95/118 (80.5%) |
| Required handoffs identified | 100% | 3/3 | 3/3 | 3/3 |
| Unnecessary handoffs | Report | 2 | 12 | 2 |
| Mean warm seconds per ticket | <5 | 3.338 | 2.964 | 3.916 |
| Index, encoder and graph startup (s) | Separate | 4.031 | 3.756 | 4.187 |

A quick refusal can be fast without solving anything. Timing is wall time from extraction through the last graph node with four workers, no queue wait, manual editing or UI rendering. Startup excludes interpreter and module imports. The draft support rate does not measure completeness. Short, generic responses can be true but still fail the ticket. These are **assistant-reviewed, provisional** scores; no human approval is implied.

## What failed and what changed

- **Baseline:** AL-06, 10, 11 and 14 resolved. AL-07 correctly calculated $1,375 but did not cite the required ratio guidance. AL-03 answered in English without the requested Spanish case-specific count. AL-09 conflated two files. AL-15 escalated instead of comparing the known issue. AL-16 cited general grade guidance rather than the product records.
- **Prompt-only comparisons:** AL-12 lost both term counts and treated semester as a loan period. v2 added a field checklist. It increased unnecessary handoffs by ten, lost AL-06 and 10, and gave unsupported standard-proration advice on AL-04. v3 shortened the instructions. It recovered AL-06 and correctly computed $4,565 on AL-12 but confused the rule in prose. It lost AL-10 and 11 versus baseline. AL-13 used the wrong request basis. On AL-17 it silently filled an unknown adjustment with false, inventing a $935 balance. Neither experiment added a new fully resolved case. Keep v1.
- **Post-run safeguard:** an extracted negative adjustment now needs explicit evidence or prior confirmation. A missing ledger is not a zero adjustment. This check was tested offline, not scored as part of the runs above.
- **Next priorities:** support separate timelines for comparisons, handle supplied reduced ceilings without asking for irrelevant fields, verify the requested response language, and check the meaning of each citation against the actual claim. A valid source ID alone is insufficient.

## Independent ranking experiment

Question-only retrieval, same frozen index, no answer-key expansion, timeline edits, graph lookups or generation. Each cell gives **any required source / all required sources** within five chunks, out of 18 source-bearing cases. AL-19 and 20 remain in the end-to-end denominator. Ranks are stored in order.

| Mode | Original question | Scope-only header removed |
|---|---:|---:|
| BM25 | 10 / 6 | 14 / 10 |
| Dense | 10 / 6 | 11 / 7 |
| Hybrid | 11 / 8 | 13 / 10 |

For AL-12, original hybrid search returned H4-LIMIT and synthetic regression examples instead of H4-RATIO. The repeated year, loan type and calendar header competed with topic terms. A single local change stripped only a standalone scope-only header from ranking text. The original ticket remains available to extraction and drafting. Hybrid gained AL-05 and AL-09 with no lost hits, reaching 72.2%, below the 90% goal. AL-01, 02, 04, 12 and 13 still missed. BM25 achieved the best focused hit rate (77.8%); the results do not demonstrate hybrid superiority. The UI uses the change when scope is available, preserving its filters. This isolated comparison does not establish a new end-to-end score.

## Audit method and reproduction

[Results CSV](results.csv) contains all 60 hosted observations. [Metrics](metrics.json) includes missing case IDs. Each [run](runs/) preserves metadata, queries' ranked IDs, predictions with evidence lines, and separate audit annotations. The answer key is joined after saving predictions. Screening for missing required citations is cumulative. A correct clarification or handoff is not an initial resolution. A clear statement that no further reduction applies counts as retaining a supplied ceiling on AL-14. Missing one side of a requested comparison fails the case.

Each audit row lists missed expected field names and unsupported one-based units in order (draft claims, then displayed calculation rows). Check against the ticket, cited source and verified inputs. A calculation relying on a fabricated payment assumption is unsupported. Generic help text and route messages are not factual units. Equivalent aliases, currency formats and structured event sequences count; absence of a withdrawal event alone is not explicit confirmation of no withdrawal. Fields lacking a structured representation count as misses. Extra hallucinated fields are not measured by recall of expected fields. Review notes and verdicts are assistant judgments, not an automated semantic oracle.

The v1 snapshot is unchanged. All variants reused these tickets for diagnosis and retest, so these are development results, not independent validation. Model variability also limits causal attribution. No full hosted rerun was performed after combining v1, the negative-adjustment safeguard and focused ranking. See the [repository instructions](../README.md) to repeat or independently review the runs.
