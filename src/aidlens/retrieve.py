"""Local keyword, dense and hybrid retrieval. No hosted model or answer key."""
import argparse
import hashlib
import json
import os
import re
import unicodedata
from functools import lru_cache
from tempfile import NamedTemporaryFile

from .config import ROOT, EMBEDDING_MODEL, EMBEDDING_REVISION
from .ingest import corpus, chunk_documents
from .query import expand

import faiss
import numpy as np
from rank_bm25 import BM25Okapi

CACHE = ROOT / "indexes"
SCOPE = "FSA-2627-H4-SCOPE"
PARENT = {SCOPE, "CC-PRD-401", "CC-JIRA-404", "CC-SUP-407"}
MODES = ("bm25", "dense", "hybrid")


def normalize(text):
    return unicodedata.normalize("NFKC", text).casefold().translate(
        str.maketrans("–—‑−", "----"))


def terms(text):
    for term in re.findall(r"\w+(?:[.,/-]\w+)*", normalize(text)):
        yield term
        parts = re.split(r"[-_/.,]", term)
        if len(parts) > 1:
            yield from parts
            yield "".join(parts)


def compatible(row, award_year, loan_type, transition):
    if award_year and row.get("award_year") and normalize(award_year) != normalize(row["award_year"]):
        if not (transition and normalize(award_year) == "2025-26" and row["source_id"] == SCOPE):
            return False
    if not loan_type:
        return True
    kind = normalize(loan_type).removeprefix("direct ").strip()
    if kind in ("parent plus", "parent plus loan"):
        return row["source_id"] in PARENT
    return kind in ("subsidized", "unsubsidized", "subsidized loan", "unsubsidized loan")


def fuse(rankings, rows):
    ranks = {}
    for method, indices in rankings.items():
        for rank, index in enumerate(indices[:10], 1):
            ranks.setdefault(index, {})[method] = rank
    scores = {i: sum(1 / (60 + r) for r in hits.values()) for i, hits in ranks.items()}
    for i in sorted(scores, key=lambda j: (-scores[j], rows[j]["chunk_id"]))[:5]:
        yield i, ranks[i], scores[i]


@lru_cache(maxsize=1)
def encoder():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(EMBEDDING_MODEL, revision=EMBEDDING_REVISION,
                               device="cpu", local_files_only=True)


def save(path, content):
    with NamedTemporaryFile(dir=path.parent, delete=False) as out:
        out.write(content)
    os.replace(out.name, path)


class Retriever:
    def __init__(self, rows, index, fingerprint):
        self.rows = rows
        self.index = index
        self.fingerprint = fingerprint
        self.bm25 = BM25Okapi([row["tokens"] for row in rows])

    def search(self, question, *, confirmed=(), award_year=None, loan_type=None,
               product_version=None, transition=False, mode="hybrid"):
        """confirmed is an ordered list of confirmed event descriptions, not inferred facts."""
        if isinstance(confirmed, str):
            raise TypeError("Pass confirmed events as a sequence, not a single string")
        if mode not in MODES or not question.strip():
            raise ValueError("Supply a nonempty question and a supported mode")
        query = "\n".join([expand(question), *confirmed])
        eligible = [i for i, row in enumerate(self.rows)
                    if compatible(row, award_year, loan_type, transition)]
        if not eligible:
            return []
        qterms = set(terms(query))
        rankings = {}
        scores = {}
        if mode != "dense":
            scores["bm25"] = self.bm25.get_scores(sorted(qterms))
        if mode != "bm25":
            model = encoder()
            prompt = "query: " + query
            if len(model.tokenizer.encode(prompt)) > model.max_seq_length:
                raise ValueError("Shorten the query or confirmed timeline to fit E5")
            vector = model.encode([prompt], normalize_embeddings=True, show_progress_bar=False)
            # Exact search over this small corpus; filter before truncating either ranking.
            distances, indices = self.index.search(vector, self.index.ntotal)
            scores["dense"] = dict(zip(indices[0], distances[0]))
        for method, values in scores.items():
            candidates = [i for i in eligible if method != "bm25" or values[i] > 0]
            rankings[method] = sorted(candidates, key=lambda i: (
                -values[i], self.rows[i]["chunk_id"]))[:10]
        results = []
        for i, ranks, rrf in fuse(rankings, self.rows):
            row = self.rows[i]
            notes = []
            matches = {}
            if not award_year or not row["award_year"]:
                notes.append("Award year unverified")
            elif normalize(award_year) != normalize(row["award_year"]):
                notes.append("Transition guidance only")
            else:
                matches["award_year"] = award_year
            if not loan_type:
                notes.append("Loan type unverified")
            elif row["source_id"] == SCOPE or normalize(loan_type).startswith(("parent", "direct parent")):
                matches["loan_type"] = loan_type
            else:
                notes.append("General student-loan context; verify specific loan coverage")
            if row["synthetic"] and not product_version:
                notes.append("Product version unverified")
            elif row["product_version"] and product_version != row["product_version"]:
                notes.append(f"Different build: {row['product_version']} vs {product_version}")
            elif row["product_version"]:
                matches["product_version"] = product_version
            if row["source_type"] in ("jira", "ticket"):
                notes.append("Historical analogy only; not current execution")
            results.append({k: v for k, v in row.items() if k != "tokens"} | {
                "ranks": ranks, "rrf": rrf,
                "scores": {m: float(s[i]) for m, s in scores.items()},
                "matched_terms": sorted(qterms.intersection(row["tokens"])),
                "matched_facts": matches, "notes": notes})
        return results


def build(fingerprint, documents, directory):
    model = encoder()
    rows = list(chunk_documents(documents, model))
    for row in rows:
        row["tokens"] = list(terms(row["source_id"] + " " + row["text"]))
    vectors = model.encode(["passage: " + row["text"] for row in rows],
                           normalize_embeddings=True, batch_size=8, show_progress_bar=False)
    if not np.allclose(np.linalg.norm(vectors, axis=1), 1):
        raise ValueError("Invalid passage embeddings")
    index = faiss.IndexFlatIP(vectors.shape[1])
    index.add(vectors)
    directory.mkdir(parents=True, exist_ok=True)
    artifacts = {"chunks.json": json.dumps(rows, ensure_ascii=False).encode(),
                 "dense.faiss": faiss.serialize_index(index).tobytes()}
    info = dict(fingerprint=fingerprint, model=EMBEDDING_MODEL, revision=EMBEDDING_REVISION,
                count=len(rows), hashes={})
    for name, payload in artifacts.items():
        save(directory / name, payload)
        info["hashes"][name] = hashlib.sha256(payload).hexdigest()
    save(directory / "metadata.json", json.dumps(info, indent=2).encode())
    return Retriever(rows, index, fingerprint)


def load(rebuild=False, root=ROOT, directory=CACHE):
    fingerprint, documents = corpus(root)
    if not rebuild:
        try:
            info = json.loads((directory / "metadata.json").read_bytes())
            if info["fingerprint"] == fingerprint:
                data = {}
                for name in ("chunks.json", "dense.faiss"):
                    payload = (directory / name).read_bytes()
                    if hashlib.sha256(payload).hexdigest() != info["hashes"][name]:
                        raise ValueError("Damaged index")
                    data[name] = payload
                rows = json.loads(data["chunks.json"])
                index = faiss.deserialize_index(np.frombuffer(data["dense.faiss"], dtype="uint8"))
                if index.ntotal == len(rows) == info["count"]:
                    return Retriever(rows, index, fingerprint)
        except (OSError, ValueError, KeyError, TypeError, RuntimeError):
            pass
    return build(fingerprint, documents, directory)


@lru_cache(maxsize=1)
def cached_retriever(fingerprint):
    """Call with corpus()[0] as the cache key across UI reruns."""
    return load()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question", nargs="?")
    parser.add_argument("--rebuild", action="store_true")
    parser.add_argument("--mode", choices=MODES, default="hybrid")
    parser.add_argument("--year")
    parser.add_argument("--loan-type")
    parser.add_argument("--transition", action="store_true")
    args = parser.parse_args()
    engine = load(args.rebuild)
    print(len(engine.rows), "chunks:", engine.fingerprint)
    if args.question:
        hits = engine.search(args.question, mode=args.mode, award_year=args.year,
                             loan_type=args.loan_type, transition=args.transition)
        print(json.dumps(hits, indent=2, ensure_ascii=False))
