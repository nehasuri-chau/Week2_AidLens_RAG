"""Offline AidLens corpus and evaluation integrity checks (Python 3.9+)."""
import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RAW = ROOT / "data/raw"
MANIFEST = ROOT / "data/source_manifest.json"
TYPES = dict(handbook=5, faq=5, prd=5, manual=5, jira=15, ticket=10,
             discussion=5, regression=5)
CATEGORIES = dict(enrollment=3, periods=3, after_payment=3, year_boundary=2,
                  calculation=3, known_issue=2, incomplete=1, conflict=1, unsupported=2)


def check(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return path.read_text(encoding="utf-8")


def index(rows, field):
    result = {}
    for row in rows:
        key = row[field]
        check(key and key not in result, f"Missing or duplicate {field}: {key}")
        result[key] = row
    return result


def corpus():
    sources = index(json.loads(read(MANIFEST)), "source_id")
    check(Counter(r["source_type"] for r in sources.values()) == TYPES, "Inventory counts")
    paths = set()
    for sid, row in sources.items():
        path = (ROOT / row["path"]).resolve()
        synthetic = row["source_type"] not in ("handbook", "faq")
        folder = RAW / ("synthetic" if synthetic else "public")
        check(folder in path.parents and path.stem == sid and path not in paths, sid)
        paths.add(path)
        body = read(path)
        check(body.strip() and sid in body and row["title"] in body, sid)
        check(row["synthetic"] is synthetic and all(row[k] for k in
              ("section", "revision", "award_year", "language")), sid)
        if synthetic:
            check("Synthetic CampusCore" in body and row["status"] in body
                  and row["product_version"] in body, sid)
            for link in row["related_ids"]:
                check(link in sources and f"[{link}]" in body, f"{sid}: {link}")
        else:
            check(row["url"].startswith("https://fsapartners.ed.gov/") and
                  row["url"] in body and row["retrieved_on"], sid)
        for target in re.findall(r'\]\(([^)]+)\)', body):
            if not target.startswith("https://"):
                dest = (path.parent / target).resolve()
                check(dest.is_file() and RAW in dest.parents, f"{sid}: {target}")
    check(paths == set(RAW.rglob("*.md")), "Unlisted or missing Markdown source")
    return sources, paths


def validate(cases, keys, sources):
    expected = {f"AL-{i:02d}" for i in range(1, 22) if i != 3}
    check(set(cases) == set(keys) == expected, "Case/key IDs")
    check(len({r["question"].strip().casefold() for r in cases.values()}) == 20,
          "Repeated question")
    check(Counter(k["category"] for k in keys.values()) == CATEGORIES, "Category counts")
    check(Counter(k["expected_route"] for k in keys.values()) ==
          dict(answer=16, clarify=1, escalate=3), "v2 route counts")
    for cid, case in cases.items():
        key = keys[cid]
        check(set(case) == {"case_id", "language", "question"} and case["question"].strip(),
              f"{cid}: unexpected input fields or empty question")
        check(case["language"] == ("es" if cid in ("AL-21", "AL-13") else "en"), cid)
        check(isinstance(key["expected_fields"], dict) and key["expected_fields"]
              and key["acceptable_conclusion"] and key["prohibited_claims"], cid)
        check(key["review_status"] in ("pending", "approved", "revise"), cid)
        check((key["expected_route"] == "clarify") == bool(key["follow_up"]), cid)
        if key["category"] == "calculation":
            check(key["required_calculation"], cid)
        ids = key["required_source_ids"]
        check(bool(ids) == (key["category"] != "unsupported"), cid)
        for group in [ids] + key["acceptable_alternative_groups"]:
            check(isinstance(group, list) and len(group) == len(set(group))
                  and set(group) <= sources.keys(), f"{cid}: invalid sources")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze", action="store_true", help="Create, never replace, v2 lock")
    args = parser.parse_args()
    sources, paths = corpus()
    inputs = [HERE / name for name in ("cases.jsonl", "answer_key.jsonl")]
    cases, keys = [index(map(json.loads, read(p).splitlines()), "case_id") for p in inputs]
    validate(cases, keys, sources)
    files = sorted(paths | set(inputs) | {MANIFEST, HERE / "review.md"})
    hashes = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in files}
    lock = HERE / "v2.lock.json"
    if args.freeze:
        with lock.open("x", encoding="utf-8") as out:
            json.dump(hashes, out, indent=2)
            out.write("\n")
    frozen = json.loads(read(lock))
    changed = [p for p in hashes.keys() | frozen.keys() if hashes.get(p) != frozen.get(p)]
    check(not changed, f"Snapshot drift: {sorted(changed)}")
    print(f"PASS: {len(paths)} sources, {len(cases)} joined tickets, {len(files)} v2 hashes")
    for field in ("expected_route", "review_status"):
        print(field, dict(Counter(k[field] for k in keys.values())))


if __name__ == "__main__":
    main()
