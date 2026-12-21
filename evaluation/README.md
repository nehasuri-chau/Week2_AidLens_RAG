# AidLens evaluation · v2 review baseline

Start with the [20-case worksheet](review.md) and [corpus findings](corpus_review.md). This is a pre-tuning benchmark, not a performance report. Neha's domain review is pending.

## Review and use

1. For each ID compare the ticket, expected conclusion, arithmetic, prohibited claims and linked evidence. Check the scored facts in [the key](answer_key.jsonl). Record reviewer, date, ID, verdict and rationale separately from the frozen files. Prioritize AL-07/08 (revised balances), AL-11 (prior-year exception), AL-17 (unknown adjustment) and AL-18 (conflict).
2. Feed only the question from [cases.jsonl](cases.jsonl) to the application, starting a new session per ticket. Use case_id for joining and language for checking the response. Never index this directory or send the key, worksheet or expected route to a model. Do not use these cases as development fixtures.
3. Save predictions before joining by case_id. Score only listed fields, mapping equivalent app names to the key; preserve event order and distinguish null from false or zero. Compare money numerically, normalize year dashes and accept equivalent wording in the question's language. Required IDs are cumulative; an alternative group, if present, requires one member. No alternatives are specified in v2.
4. Score initial resolution over all 20. The planned 16 answers, one clarification and three handoffs imply a ceiling of 80%, not a measured result. AL-19/20 lack gold sources: exclude them from retrieval hit rate, not routing. Use a separate retrieval-only pass for all 18 source-bearing inputs; one hit at five is not full evidence coverage. Record each missing required source. Never count a successful follow-up as first-contact resolution.

## Offline verification

From the repository root with Python 3.9+ run:

    uv run --locked python -B evaluation/validate.py

No packages, network or credentials are needed. The validator checks structure and compares SHA-256 hashes for 55 Markdown records, the manifest, both JSONL files and the worksheet against [v2.lock.json](v2.lock.json). It does not certify semantic accuracy or execute the app.

The initial --freeze option creates the lock exclusively; it is not a routine repair command. A hash mismatch means inspect the changes. Keep the locked files and lock together in version control; hashes detect drift but cannot restore content. For approved changes preserve v2, create a new version with revised cases/key and matching worksheet, update the validator's version and expected counts if needed, then generate a new lock and document the reason before tuning.

## Version boundary

V2 retires one ticket and adds a new Spanish annual enrollment comparison (AL-21). Its key was written and frozen before the hosted run. The app sample has different values. The 19 other inputs and their keys are unchanged. No historical case has been rescored as a new case.

[Current results](results.csv) and [metrics](metrics.json) include only complete runs marked benchmark v2. Historical v1 aggregate scores remain in [history-v1.json](history-v1.json). The retired ticket and its per-case data were removed from the working files, so earlier run folders contain only the 19 shared rows. Do not treat those folders as full benchmarks. The old lock records the original hashes for provenance only. The [report](report.md) explains the comparison.
