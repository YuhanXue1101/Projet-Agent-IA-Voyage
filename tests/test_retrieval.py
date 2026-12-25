import json
from pathlib import Path

import pytest

from travelagent.models import Request
from travelagent.retrieval import interest_query, rank, retrieve, split, tokens

CASES = json.loads(Path("evaluation/retrieval_dev.json").read_text(encoding="utf-8"))


def test_accents_and_plurals():
    assert tokens("The Gaudí museums") == ["gaudi", "museum"]


def test_split_drops_headings_hatnotes_and_fragments():
    text = (
        "== See ==\nFor another Rome, see Rome (Georgia).\nToo short...\n"
        "The old town has many museums. It also has a long sandy beach."
    )
    assert split(text) == ["The old town has many museums.", "It also has a long sandy beach."]


def test_rank_prefers_rare_words():
    passages = ["museum park museum", "park beach", "park garden"]
    assert rank("park beach", passages)[0][1] == 1
    assert rank("opera", passages) == [] and rank("park", []) == []


def test_sources_and_limit():
    found = retrieve("Roman history palaces fountains", "Rome", k=1)
    assert len(found) == 1
    assert "oldid=" in found[0].url and "CC BY-SA" in found[0].license
    assert found[0].captured_at.year == 2026


@pytest.mark.parametrize("case", [c for c in CASES if not c["expected"]], ids=lambda c: c["query"])
def test_abstains_without_a_match(case):
    assert retrieve(case["query"], case["city"]) == []


def test_expected_passages_exist():
    for case in CASES:
        if case["expected"]:
            everything = retrieve(case["expected"], case["city"], k=50)
            assert any(case["expected"] in e.text for e in everything), case["query"]


def test_interest_query():
    q = Request(preferences={"interests": ["nature", "jazz"]})
    assert "beach" in interest_query(q) and "jazz" in interest_query(q)
    assert interest_query(Request()) == ""
