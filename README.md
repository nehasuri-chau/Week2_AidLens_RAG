# Week2_AidLens_RAG
## AidLens · local setup

A course prototype for investigating synthetic Direct Loan support tickets. The
[corpus](data/README.md) and [evaluation baseline](evaluation/README.md) are
separate. Only manifest-listed source records are candidates for indexing.
This milestone verifies dependencies and model access, not a working chat app.

### Reproduce the environment

From this repository root with uv on macOS arm64 (Python 3.12.16):

```sh
uv venv --python 3.12.16 .venv
uv pip sync --python .venv/bin/python requirements.txt
uv pip check --python .venv/bin/python
source .venv/bin/activate
export PYTHONPATH=src
python evaluation/validate.py
python -m aidlens.check_setup
```

The first model run needs network access and roughly 1.1 GB for multilingual
E5-base. The revision is pinned in [config.py](src/aidlens/config.py).
Repeat with `python -m aidlens.check_setup --offline` to test the cache.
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
python -m aidlens.check_setup --provider
```

This separate check sends a short synthetic Spanish sentence for JSON extraction
and may incur usage charges. Exit 0 means the expected value was returned;
2 means configuration is missing; 1 means the call or response failed. Without
a successful call, treat generation as unverified and use local checks only.

[requirements.in](requirements.in) lists direct dependencies. To refresh pins
intentionally, run `uv pip compile --python .venv/bin/python requirements.in -o requirements.txt --no-header`,
then sync and rerun the checks. The lock targets the tested platform.
