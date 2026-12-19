"""Isolated local ablation: scope header removal, same index and candidates."""
import json
from aidlens.evaluate import BASE, records
from aidlens.query import focus
from aidlens.retrieve import MODES, load


def compare(engine, tickets):
    for ticket in tickets:
        q = focus(ticket["question"])
        yield dict(case_id=ticket["case_id"], query=q, **{
            mode: [r["source_id"] for r in engine.search(q, mode=mode)] for mode in MODES})


if __name__ == "__main__":
    engine = load()
    for row in compare(engine, records(BASE/"cases.jsonl")):
        print(json.dumps(row, ensure_ascii=False))
