"""Run with PYTHONPATH=src python -m aidlens.check_setup."""
import argparse
import importlib
import json
import sys

from .config import EMBEDDING_MODEL, EMBEDDING_REVISION, OPENROUTER_URL, provider_settings


def check_local(offline):
    for package in ("langchain", "langchain_openai", "langgraph.graph", "pandas",
                    "pydantic", "pytest", "rank_bm25", "streamlit"):
        importlib.import_module(package)
    import faiss
    import numpy as np
    from sentence_transformers import SentenceTransformer

    print("PASS: dependency imports on Python", sys.version.split()[0])
    model = SentenceTransformer(EMBEDDING_MODEL, revision=EMBEDDING_REVISION,
                                device="cpu", local_files_only=offline)
    vectors = model.encode([
        "query: Why did my enrollment change after I dropped a course?",
        "query: ¿Por qué cambió mi matrícula al dar de baja una asignatura?",
        "passage: Withdrawing from a course changes enrolled credit hours.",
        "passage: A library card allows borrowing books from the campus library.",
    ], normalize_embeddings=True, show_progress_bar=False)
    if vectors.shape != (4, 768) or not np.allclose(np.linalg.norm(vectors, axis=1), 1):
        raise ValueError("Unexpected embedding shape or normalization")
    index = faiss.IndexFlatIP(vectors.shape[1])
    index.add(vectors[2:])
    scores, ids = index.search(vectors[:2], 2)
    if not np.all(ids[:, 0] == 0) or not np.all(scores[:, 0] > scores[:, 1]):
        raise ValueError("English/Spanish ranking check failed")
    print("PASS: E5 + FAISS, 768 dimensions; EN/ES top scores:", scores[:, 0].round(4))


def check_provider():
    model, key = provider_settings()
    if not key or not model:
        print("SKIP: configure OPENROUTER_API_KEY and OPENROUTER_MODEL; retrieval only.")
        return 2
    from openai import OpenAI
    schema = {"type": "object", "properties": {"credits": {"type": "integer"}},
              "required": ["credits"], "additionalProperties": False}
    try:
        with OpenAI(base_url=OPENROUTER_URL, api_key=key, timeout=20, max_retries=1) as client:
            response = client.chat.completions.create(
                model=model, max_tokens=64,
                messages=[{"role": "user", "content":
                           "Synthetic example: La matrícula es de nueve créditos. Extract credits."}],
                response_format={"type": "json_schema", "json_schema": {
                    "name": "credit_check", "strict": True, "schema": schema}},
                extra_body={"provider": {"require_parameters": True}},
            )
        if json.loads(response.choices[0].message.content) != {"credits": 9}:
            print("FAIL: unexpected structured output")
            return 1
    except Exception as exc:
        print("FAIL: provider", type(exc).__name__, "HTTP", getattr(exc, "status_code", None))
        return 1
    print("PASS: OpenRouter structured synthetic response")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true", help="Only use cached embedding files")
    parser.add_argument("--provider", action="store_true", help="Run only the hosted smoke test")
    args = parser.parse_args()
    if args.provider:
        if args.offline:
            parser.error("--offline and --provider are mutually exclusive")
        return check_provider()
    check_local(args.offline)
    return 0


if __name__ == "__main__":
    sys.exit(main())
