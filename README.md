# Week2_AidLens_RAG

**[Start here: current implementation prompt through M9](docs/AidLens-Implementation-M9.md)**

[M7.1 reliability spec](docs/AidLens-Implementation-M7.1.md) · [Original M8 handoff](docs/AidLens-Implementation-M8.md) · [Evaluation report](evaluation/report.md)

## AidLens · local setup

A course prototype for investigating synthetic Direct Loan support tickets. The
[corpus](data/README.md) and [evaluation baseline](evaluation/README.md) are
separate. Only manifest-listed source records are candidates for indexing.
See M6 below for the Streamlit investigation workspace.

### Reproduce the environment

From the repository root with [uv](https://docs.astral.sh/uv/) on your PATH
(tested on macOS arm64, Python 3.12.16). No activation or PYTHONPATH is needed.
For an existing setup, launch directly with `uv run streamlit run app.py`.
For a fresh checkout, first run:

```sh
uv sync --locked
uv run python evaluation/validate.py
uv run python -m aidlens.check_setup
```

The first model run needs network access and roughly 1.1 GB for multilingual
E5-base. The revision is pinned in [config.py](src/aidlens/config.py).
Repeat with `uv run python -m aidlens.check_setup --offline` to test the cache.
Two independent toy queries (English and Spanish) must prefer the enrollment
passage over a library passage in a temporary FAISS index. No evaluation
tickets are used. This is not a retrieval benchmark.
On macOS import the configuration before FAISS or PyTorch so the tested
single-thread and tokenizer defaults apply before native libraries load.

### Optional hosted smoke test

Copy [.env.example](.env.example) to a local .env only if it does not exist.
Set OPENROUTER_API_KEY locally using [OpenRouter keys](https://openrouter.ai/settings/keys).
OPENROUTER_MODEL defaults in the example to openai/gpt-4.1-mini; use a model
with structured output support. Shell values take precedence over file values.
Never include credentials in code, chat, screenshots or version control.

```sh
uv run python -m aidlens.check_setup --provider
```

This separate check sends a short synthetic Spanish sentence for JSON extraction
and may incur usage charges. Exit 0 means the expected value was returned;
2 means configuration is missing; 1 means the call or response failed. Without
a successful call, treat generation as unverified and use local checks only.

[pyproject.toml](pyproject.toml) declares the application and development dependencies.
Use `uv add PACKAGE` or `uv add --dev PACKAGE`, then commit [uv.lock](uv.lock)
with the project metadata. The default sync includes pytest and installs the
local source package in editable mode. Use `uv sync --locked` for a reproducible
install. Keep the repository checkout for data and prompts.

[requirements.txt](requirements.txt) is a generated course export, not the
source of truth. Refresh it after dependency changes:

```sh
uv export --locked --no-hashes --no-annotate -o requirements.txt
```

## M5 · local hybrid retrieval

After setup, from the repository root:

```sh
uv run python -m aidlens.retrieve --rebuild
uv run python -m aidlens.retrieve "CC-JIRA-104"
uv run python -m aidlens.retrieve "¿Cuándo se debe comprobar la matrícula antes de cada desembolso?" --mode dense
uv run python -m aidlens.retrieve "Which award year applies before July?" --year 2025-26 --transition
uv run pytest -q
```

The pinned E5 model must already be cached (run the setup check once online).
No OpenRouter calls are made. Only Markdown listed in the source manifest
under data/raw is ingested. The current 55 short records stay intact. Navigation
links are retained as metadata, not indexed as evidence. Larger documents split
at section or line boundaries with a 400-token budget including the passage
prefix; oversized prose uses 40-token overlap. Oversized tables and fenced
traces require manual splitting rather than silent truncation.

The ignored indexes directory contains chunks.json (FAISS row order, metadata,
text and BM25 tokens), dense.faiss (normalized inner products), and metadata.json
(model, revision, fingerprint and artifact checksums). BM25 statistics are
reconstructed from the stored tokens. A source, manifest or retrieval-code
change invalidates the cache. Load only locally generated index files.

For application use, import corpus from aidlens.ingest and cached_retriever
from aidlens.retrieve. Use cached_retriever(corpus()[0]) across UI reruns.
Call search with the original question and optional confirmed event strings
in chronological order. Pass award_year (YYYY-YY), loan_type, product_version
and transition explicitly from confirmed state. Do not infer a year from the
payment date. Use transition=True only for a transition question; it permits
the specific prior-year exception in H4-SCOPE, not other historical guidance.
Use Direct Subsidized, Direct Unsubsidized or Parent PLUS as loan types;
omit unknowns. Unsupported types return no evidence.

Modes: bm25, dense and hybrid (default). Each method keeps up to ten eligible
candidates. Hybrid sums 1/(60 + one-based rank) by chunk and breaks ties by
chunk ID. Inspect the original method scores and ranks, matched terms, scope
metadata, caveats and evidence text in up to five results. Ranks do not measure
confidence. A matching reproduction is not proof of current execution.
The smoke fixtures are separate from the frozen 20-case benchmark.

## M6 · run the investigation workspace

From the repository root after M4 and M5:

```sh
uv run streamlit run app.py
```

Open http://127.0.0.1:8501. Keep the terminal open; Ctrl+C stops the server.
Restart after editing imported modules (file watching is off). The server binds
to loopback. No real student data is permitted. The synthetic-only confirmation
and identifier checks are safeguards, not a de-identification service. OpenRouter
receives synthetic text for extraction and reviewed facts plus selected evidence
for drafting. Hosted calls may incur charges. Without a working provider, use
the labeled local retrieval view, not the draft as an evaluated answer.

1. Choose **Spring balance** or enter a synthetic English or Spanish ticket.
   Select **Review timeline**. Check every inferred field and event against
   the ticket. Edit the grid in effective order; scroll horizontally for
   posting details. Record money without currency separators. Blank means
   unknown. Use fall-spring for the two-term calculator and semester for calendar.
2. **Confirm & investigate** checks for missing facts and conflicts, retrieves
   applicable evidence, calculates in Decimal and requests a cited draft.
   For the spring sample, leave adjustment unknown, then answer **No adjustment**.
   The expected balance is $0, based on 12/24 × $5,500 less $2,750.
3. **Edit timeline & facts** discards the prior result. To try the alternative
   grade scenario replace withdrawal with incomplete, remove dropped-credit
   values, correct source text and confirm continued enrollment. Alternatively
   send a correction using the follow-up box and recheck the updated facts.
4. **New case** clears per-case state. Try **Ledger conflict** (simulated
   handoff, no external action) or **Consulta en español** (annual enrollment percentage).
   Expand evidence to inspect the precise source line and full summary.

The application separates structured extraction and human review from the
stateless LangGraph decision workflow. Calculations cover reviewed annual
two-semester examples only. The application validates citation IDs, line
references and output format; human review is still necessary for meaning.
Primary-source lookups supplement the original hybrid ranking for drafting.
Use the unmodified search method for retrieval benchmarks and record supplemental
lookups separately. No production system is accessed and no messages are sent.
Run offline tests with `uv run pytest -q`.

## M7 · evaluation

See the [measured results and limitations](evaluation/report.md). From the
repository root, run:

    uv run python evaluation/validate.py
    uv run python evaluation/score.py
    uv run python evaluation/compare_search.py

These are offline. Scoring rebuilds results.csv and metrics.json from saved
runs with audit.jsonl annotations. The search comparison prints JSONL to stdout.
To collect a **new paid** run, use a fresh name:

    uv run python -m aidlens.evaluate trial_01 --workers 4 --extraction v4

OpenRouter sees only synthetic inputs and selected excerpts. Never substitute
private tickets. Existing run folders cannot be overwritten. The original
baseline/revised/compact runs used extraction prompts v1/v2/v3 respectively
and draft v1. M7.1 uses sparse extraction v4, bilingual domain expansion,
checked local response templates for supported operations, and draft v2 for other questions.
Review predictions against the key before adding an audit.jsonl in that run
folder, following the report's rubric. Do not copy prior verdicts. Then rerun
score.py. No evaluation files belong in the retrieval index.

## M8 · candidate QA scenarios

After an investigation, select **Generate QA scenarios**. The app uses the
reviewed model-extracted case and local rules, with no extra provider call.
For Spring balance, confirm no adjustment and expand Posted reversal to
see a changed ledger assumption and a separate calculation. Inspect test
inventory shows all five synthetic specifications, not just search results.
Related IDs come from topic mappings for this inventory; differences are
review prompts, not evidence that a test passed or that coverage is absent.
Editing the timeline or starting a new case removes old proposals.

## M7.1 · reliability update

The current app uses v4 observations, bilingual search expansion and reviewed
evidence-bound wording for numerical cases and selected policy comparisons.
Some answers use local templates, not a second generative call. The last three v1 runs scored 15/20. V2 retained 19 tickets and changed one; the new hosted score is 16/20. The shared cases contributed 15 resolutions in both final runs. See the [versioned report](evaluation/report.md) and [spec](docs/AidLens-Implementation-M7.1.md). Run `uv run python evaluation/replay.py` for an offline comparison against stored v2 predictions, not a fresh score.
