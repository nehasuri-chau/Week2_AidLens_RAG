"""Offline scoring from stored predictions plus per-case reviewer annotations."""
import csv
import json
from pathlib import Path
from statistics import mean

BASE = Path(__file__).resolve().parent
MODES = ("bm25", "dense", "hybrid")


def keyed(path):
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    mapped = {r["case_id"]: r for r in rows}
    if len(rows) != 20 or len(mapped) != 20:
        raise ValueError(f"Expected 20 unique rows: {path}")
    return mapped


def retrieval(ranks, keys):
    gold = {k: set(v["required_source_ids"]) for k, v in keys.items() if v["required_source_ids"]}
    summary = {}
    for mode in MODES:
        matches = {k: ids.intersection(ranks[k][mode][:5]) for k, ids in gold.items()}
        summary[mode] = dict(hit=sum(bool(v) for v in matches.values()), total=len(gold),
                             full=sum(v == gold[k] for k, v in matches.items()),
                             misses=[k for k, v in matches.items() if not v])
    return summary


def score(folder):
    cases, keys = keyed(BASE/"cases.jsonl"), keyed(BASE/"answer_key.jsonl")
    predictions, ranks, audit = [keyed(folder/file) for file in
                                ("predictions.jsonl","ranking.jsonl","audit.jsonl")]
    if not cases.keys() == keys.keys() == predictions.keys() == ranks.keys() == audit.keys():
        raise ValueError("Unpaired case IDs")
    rows = []
    for cid, key in keys.items():
        p, a = predictions[cid], audit[cid]
        route = key["expected_route"]
        citations = [c["source"] for c in p["citations"]]
        expected = key["required_source_ids"]
        units = len(p["citations"]) + len(p["steps"])
        if not set(a["missed_fields"]) <= key["expected_fields"].keys():
            raise ValueError(cid)
        if not set(a["unsupported_units"]) <= set(range(1, units+1)):
            raise ValueError(cid)
        correct = a["verdict"] == "pass" and p["route"] == route
        resolved = correct and route == "answer" and not a["unsupported_units"] and set(expected) <= set(citations)
        text = [p["message"], *(c["text"] for c in p["citations"]), *p["steps"]]
        rows.append(dict(run=folder.name, case_id=cid, language=cases[cid]["language"],
            question=cases[cid]["question"], expected=route, actual=p["route"], code=p["code"],
            conclusion=key["acceptable_conclusion"], response=" | ".join(filter(bool, text)),
            verdict=a["verdict"], failure=a["reason"], resolved=int(resolved), seconds=p["seconds"],
            expected_sources=" ".join(expected), cited=" ".join(citations),
            returned=" ".join(h["id"] for h in p["hits"]),
            **{m:" ".join(ranks[cid][m]) for m in MODES},
            missing_hybrid=" ".join(sorted(set(expected)-set(ranks[cid]["hybrid"]))),
            fields=len(key["expected_fields"]), missed_fields=" ".join(a["missed_fields"]),
            units=units, unsupported=len(a["unsupported_units"])))
    def total(field):
        return sum(r[field] for r in rows)
    summary = dict(resolved=total("resolved"), units=total("units"), unsupported=total("unsupported"),
        fields=total("fields"), missed=sum(len(a["missed_fields"]) for a in audit.values()),
        seconds=round(mean(r["seconds"] for r in rows), 3),
        cold=json.loads((folder/"metadata.json").read_text())["cold_seconds"],
        escalated=sum(r["actual"] == r["expected"] == "escalate" for r in rows),
        required=sum(r["expected"] == "escalate" for r in rows),
        unnecessary=sum(r["actual"] == "escalate" != r["expected"] for r in rows),
        retrieval=retrieval(ranks, keys))
    return rows, summary


if __name__ == "__main__":
    results, metrics = [], {}
    for folder in sorted((BASE/"runs").glob("*/audit.jsonl")):
        meta = json.loads((folder.parent/"metadata.json").read_text())
        if meta.get("benchmark") != "v2":
            continue  # Retired v1 cases are never joined to v2 expectations.
        rows, metrics[folder.parent.name] = score(folder.parent)
        results.extend(rows)
    if not results:
        raise SystemExit("No reviewed v2 runs; existing exports left intact.")
    with (BASE/"results.csv").open("w", newline="", encoding="utf-8-sig") as out:
        writer = csv.DictWriter(out, fieldnames=results[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(results)
    with (BASE/"results.csv").open(encoding="utf-8-sig") as saved:
        if list(csv.DictReader(saved)) != [{k:str(v) for k,v in r.items()} for r in results]:
            raise ValueError("CSV round trip failed")
    (BASE/"metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
    print(f"Verified {len(results)} rows")
