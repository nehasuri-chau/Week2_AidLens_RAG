"""Independent M5 checks. Never read the evaluation set."""
import json
from pathlib import Path

import pytest

from aidlens.ingest import corpus, split, LIMIT
from aidlens.retrieve import CACHE, SCOPE, encoder, fuse, load, terms


@pytest.fixture(scope="module")
def engine():
    return load()


def test_inventory(engine):
    _, docs = corpus()
    assert len(docs) == len(engine.rows) == engine.index.ntotal == 55
    assert {m["source_id"] for m, _ in docs} == {r["source_id"] for r in engine.rows}
    for row in engine.rows:
        assert row["path"].startswith("data/raw/")
        assert "## Related evidence" not in row["text"]
        assert len(encoder().tokenizer.encode("passage: " + row["text"])) <= LIMIT
    manual = next(r for r in engine.rows if r["source_id"] == "CC-MAN-102")
    assert "CC-JIRA-104" in manual["related_ids"]
    assert "cc-jira-104" not in manual["tokens"]


def test_exact_and_paraphrase(engine):
    result = engine.search("CC-JIRA-104", product_version="26.3")[0]
    assert result["source_id"] == "CC-JIRA-104"
    assert result["ranks"]["bm25"] == 1
    assert any("Different build" in note for note in result["notes"])
    assert any("analogy" in note for note in result["notes"])
    assert "ledger_net=2250" in result["text"]
    hits = engine.search("The balance cache still subtracts the original payout after we posted a refund.")
    assert hits[0]["source_id"] == "CC-JIRA-104"
    assert "CC-SUP-107" in {r["source_id"] for r in hits}
    assert len({r["chunk_id"] for r in hits}) == len(hits) == 5


def test_spanish(engine):
    q = "¿Cuándo se debe comprobar la matrícula antes de cada desembolso?"
    for mode in ("dense", "hybrid"):
        assert engine.search(q, mode=mode)[0]["source_id"] == "FSA-2627-FAQ-16"


def test_filters(engine):
    for mode in ("bm25", "dense", "hybrid"):
        opts = dict(mode=mode, award_year="2025–26")
        assert not engine.search("CC-JIRA-104", **opts)
        hits = engine.search("Which award year applies before July?", transition=True, **opts)
        assert [h["source_id"] for h in hits] == [SCOPE]
        assert "Transition guidance only" in hits[0]["notes"]
        assert not engine.search("annual limit", loan_type="Pell Grant", mode=mode)
        parent = engine.search("Parent PLUS schedule", loan_type="Direct Parent PLUS", mode=mode)
        assert parent and all(h["source_id"] in {SCOPE, "CC-PRD-401", "CC-JIRA-404",
                                                "CC-SUP-407"} for h in parent)


def test_confirmed_event(engine):
    hits = engine.search("Details", confirmed=["CC-JIRA-104"], mode="bm25",
                         award_year="2026-27", product_version="26.2")
    assert hits[0]["source_id"] == "CC-JIRA-104"
    assert hits[0]["matched_facts"] == {"award_year": "2026-27", "product_version": "26.2"}
    assert {"cc-jira-104", "ccjira104", "2026-07-01"} <= set(terms("CC-JIRA-104 2026-07-01"))


def test_fusion():
    rows = [{"chunk_id": name} for name in "bac"]
    ranked = list(fuse({"bm25": [0, 1, 2], "dense": [1, 0]}, rows))
    assert [r[0] for r in ranked] == [1, 0, 2]
    assert ranked[0][2] == pytest.approx(1/61 + 1/62)
    assert ranked[2][2] == pytest.approx(1/63)


def test_long_text():
    tokenizer = encoder().tokenizer
    trace = "~~~\npaid=1500\nnet=1400\n~~~"
    table = "| term | credits |\n|---|---|\n| fall | 9 |"
    text = "# History\n" + "fall registration " * 350 + "\n## Audit\n" + trace + "\n" + table
    chunks = list(split(text, tokenizer))
    assert len(chunks) > 1
    assert all(len(tokenizer.encode("passage: " + c)) <= LIMIT for c in chunks)
    assert any(trace in c for c in chunks) and any(table in c for c in chunks)


def test_reload(engine):
    before = (CACHE / "metadata.json").stat().st_mtime_ns
    other = load()
    assert before == (CACHE / "metadata.json").stat().st_mtime_ns
    assert other.rows == engine.rows
    assert other.search("CC-JIRA-104") == engine.search("CC-JIRA-104")


def test_drift_and_exclusion(tmp_path):
    raw = tmp_path / "data/raw"
    raw.mkdir(parents=True)
    manifest = tmp_path / "data/source_manifest.json"
    records = [{"source_id": str(i), "path": f"data/raw/{i}.md", "award_year": "2026-27"}
               for i in range(3)]
    manifest.write_text(json.dumps(records))
    for i in range(3):
        (raw / f"{i}.md").write_text(f"# Snapshot {i}\nRegistration changed.")
    directory = tmp_path / "indexes"
    before = load(root=tmp_path, directory=directory)
    (raw / "0.md").write_text("# Updated\nAdjusted credits.")
    after = load(root=tmp_path, directory=directory)
    assert after.fingerprint != before.fingerprint
    assert "Adjusted" in after.rows[0]["text"]
    (directory / "dense.faiss").write_bytes(b"broken")
    assert load(root=tmp_path, directory=directory).index.ntotal == 3
    records[0]["path"] = "data/raw/../../evaluation/cases.jsonl"
    manifest.write_text(json.dumps(records))
    with pytest.raises(ValueError, match="Invalid"):
        corpus(tmp_path)
