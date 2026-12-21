"""Record predictions before opening the answer key. No UI or gold corrections."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
import re
from time import perf_counter

from .config import ROOT, EMBEDDING_REVISION, provider_settings
from .graph import workflow, lines
from .model import extract
from .retrieve import load, encoder, MODES

BASE = ROOT / "evaluation"


def records(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def predict(ticket, graph, version):
    q = ticket["question"]
    row = dict(case_id=ticket["case_id"], route="error", citations=[], steps=[], hits=[], facts={})
    start = perf_counter()
    try:
        case = extract(q, version=version)
        row["facts"] = case.model_dump(mode="json")
        result = graph.invoke({"question": q, "case": case})
        hits = result["hits"]
        by_id = {h["source_id"]: h for h in hits}
        claims = [dict(text=c.text, source=c.source_id,
                       evidence=lines(by_id[c.source_id])[c.line-1]) for c in result["claims"]]
        row.update(route=result["route"], code=result["code"], message=result["message"],
                   steps=result["steps"], citations=claims,
                   hits=[dict(id=h["source_id"], ranks=h["ranks"],
                              lookup=h.get("lookup")) for h in hits])
    except Exception as exc:
        row["code"] = type(exc).__name__
    row["seconds"] = round(perf_counter()-start, 3)
    return row


def run(name, workers, version):
    if not re.fullmatch("[a-zA-Z0-9_-]+", name) or not 1 <= workers <= 4:
        raise ValueError("Use a unique run name and 1–4 workers")
    model, key = provider_settings()
    if not model or not key:
        raise RuntimeError("Configure OpenRouter before evaluating")
    tickets = records(BASE/"cases.jsonl")
    lock = json.loads((BASE/"v2.lock.json").read_text())
    for path, expected in lock.items():
        if path.startswith("evaluation/") and path != "evaluation/cases.jsonl":
            continue
        if hashlib.sha256((ROOT/path).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Snapshot drift: {path}")
    folder = BASE/"runs"/name
    folder.mkdir(parents=True, exist_ok=False)
    start = perf_counter()
    engine = load()
    encoder()
    graph = workflow(engine)
    meta = dict(run=name, benchmark="v2", workers=workers, extraction=version, utc=datetime.now(timezone.utc).isoformat(),
                cold_seconds=round(perf_counter()-start, 3), model=model,
                embedding_revision=EMBEDDING_REVISION, index=engine.fingerprint,
                hashes={p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                        for p in [*(ROOT/"prompts").glob("*.txt"), *(ROOT/"src/aidlens").glob("*.py")]})
    (folder/"metadata.json").write_text(json.dumps(meta, indent=2))
    with (folder/"ranking.jsonl").open("x") as out:
        for t in tickets:
            ranks = {m: [h["source_id"] for h in engine.search(t["question"], mode=m)] for m in MODES}
            print(json.dumps(dict(case_id=t["case_id"], **ranks)), file=out)
    with (folder/"predictions.jsonl").open("x") as out, ThreadPoolExecutor(workers) as pool:
        for row in pool.map(lambda t: predict(t, graph, version), tickets):
            print(json.dumps(row, ensure_ascii=False), file=out, flush=True)
            print(row["case_id"], row["route"], row["code"], row["seconds"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--extraction", choices=("v1", "v2", "v3", "v4"), default="v4")
    args = parser.parse_args()
    run(args.name, args.workers, args.extraction)
