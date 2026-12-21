"""Offline check of a current benchmark run; reuses saved model outputs."""
import json
from aidlens.evaluate import BASE, records
from aidlens.graph import workflow, lines
from aidlens.model import Case, Claim, Draft
from aidlens.retrieve import load


def main():
    folder = BASE / "runs/v2_first"
    tickets = {r["case_id"]: r["question"] for r in records(BASE/"cases.jsonl")}
    engine = load()
    output = []
    for prediction in records(folder/"predictions.jsonl"):
        cid = prediction["case_id"]
        c = Case.model_validate(prediction["facts"])
        def cached(name, schema, request):
            if not prediction["citations"]:
                raise ValueError("No stored answer")
            claims = []
            for claim in prediction["citations"]:
                source = next(row for row in request["evidence"] if row["source_id"] == claim["source"])
                n = next(k for k, text in source["lines"].items() if text == claim["evidence"])
                claims.append(Claim(text=claim["text"], source_id=claim["source"], line=n))
            return Draft(route="answer",claims=claims)
        result = workflow(engine,cached).invoke(dict(case=c,question=tickets[cid]))
        hits = {h["source_id"]: h for h in result["hits"]}
        claims = [dict(text=cl.text,source=cl.source_id,evidence=lines(hits[cl.source_id])[cl.line-1])
                  for cl in result["claims"]]
        changed = (claims != prediction["citations"] or result["steps"] != prediction["steps"]
                   or result["route"] != prediction["route"])
        if changed:
            output.append(dict(case_id=cid,previous=prediction["route"],now=result["route"],
                               claims=claims,steps=result["steps"]))
    print(json.dumps(output,indent=2,ensure_ascii=False))


if __name__ == "__main__":
    main()
