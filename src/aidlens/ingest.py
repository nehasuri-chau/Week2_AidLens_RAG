"""Manifest-only ingestion and token-budgeted Markdown chunking."""
import hashlib
import json
import re
from pathlib import Path

from .config import ROOT, EMBEDDING_MODEL, EMBEDDING_REVISION

LIMIT = 400
OVERLAP = 40


def corpus(root=ROOT):
    raw = (root / "data/raw").resolve()
    manifest = (root / "data/source_manifest.json").read_bytes()
    digest = hashlib.sha256(manifest)
    for item in (EMBEDDING_MODEL, EMBEDDING_REVISION, str(LIMIT), str(OVERLAP)):
        digest.update(item.encode())
    for module in ("ingest.py", "retrieve.py"):
        digest.update(Path(__file__).with_name(module).read_bytes())
    documents = []
    seen = set()
    for meta in json.loads(manifest):
        path = (root / meta["path"]).resolve()
        sid = meta["source_id"]
        if raw not in path.parents or path.suffix != ".md" or sid in seen or path in seen:
            raise ValueError(f"Invalid or duplicate source: {sid}")
        seen.update((sid, path))
        content = path.read_bytes()
        digest.update(hashlib.sha256(content).digest())
        body = re.split(r"(?m)^(?:## Related evidence\s*$|Source: \[)", content.decode())[0]
        body = re.sub(r"(?m)^\*\*Synthetic CampusCore .*?\nDirect Loans · .*$", "", body)
        body = re.sub(r"(?m)[ \t]+$", "", body)
        body = re.sub(r"\n{3,}", "\n\n", body).strip()
        if not body:
            raise ValueError(f"Empty source: {sid}")
        documents.append((meta, body))
    if not documents:
        raise ValueError("Empty manifest")
    return digest.hexdigest(), documents


def split(body, tokenizer, limit=LIMIT):
    """Prefer complete headings/paragraphs. Never silently truncate evidence."""
    def fits(text):
        return len(tokenizer.encode("passage: " + text)) <= limit

    if fits(body):
        yield body
        return
    # Keep fenced traces and consecutive Markdown table rows atomic.
    blocks = re.findall(
        r"(?ms)^~~~.*?^~~~|^```.*?^```|^\|[^\n]*(?:\n\|[^\n]*)*|^[^\n]+", body
    )
    current = ""
    for block in blocks:
        if block.startswith("#") and len(tokenizer.encode(current)) >= 250:
            yield current
            current = ""
        if not fits(block) and block.startswith(("~~~", "```", "|")):
            raise ValueError("Oversize table/trace: split the source at a semantic boundary")
        candidate = (current + "\n" + block).strip()
        if fits(candidate):
            current = candidate
            continue
        if current:
            yield current
        current = block
        while not fits(current):
            tokens = tokenizer(current, add_special_tokens=False, return_offsets_mapping=True)
            offsets = tokens["offset_mapping"]
            end = min(limit - 5, len(offsets))
            while end and not fits(current[:offsets[end-1][1]]):
                end -= 1
            if end <= OVERLAP:
                raise ValueError("Cannot split within token budget")
            yield current[:offsets[end-1][1]]
            start = offsets[end-OVERLAP][0]
            if not start:
                raise ValueError("Tokenizer failed to advance")
            current = current[start:]
    if current:
        yield current


def chunk_documents(documents, model):
    for meta, body in documents:
        for i, text in enumerate(split(body, model.tokenizer, min(LIMIT, model.max_seq_length))):
            yield dict({"applicable_from": None, "applicable_to": None,
                        "product_version": None, "status": None, "related_ids": [],
                        "created_on": None, "retrieved_on": None},
                       **meta, chunk_id=f"{meta['source_id']}:{i:03}", text=text)
