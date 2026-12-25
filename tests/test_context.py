import json

import pytest

from travelagent.__main__ import REFERENCE
from travelagent.context import build_context
from travelagent.harness import run
from travelagent.models import Request, Results
from travelagent.retrieval import retrieve


def test_search_receives_only_its_constraints():
    q = Request(**REFERENCE)
    stay = build_context(q, Results(), "accommodation", retrieve("museums", "Rome"))
    assert set(stay.constraints) == {"destination", "start", "end", "adults", "budget_cents"}
    assert stay.results == {} and stay.excerpts == [] and stay.unknown == []
    assert "origin" in build_context(q, Results(), "transport").constraints
    assert "preferences" in build_context(q, Results(), "activities").constraints


def test_planning_receives_limited_results_and_inputs_do_not_change():
    state = run(REFERENCE)
    before = state.model_dump_json()
    context = build_context(state.request, state.results, "planning", limit=1)
    assert [f["name"] for f in context.results["flights"]] == ["Eco"]
    assert [s["name"] for s in context.results["stays"]] == ["Studio"]
    assert len(context.results["activities"]) == len(context.results["weather"]) == 5
    assert state.model_dump_json() == before


def test_absent_information_is_named():
    q = Request(intent="planning", destination="Rome", budget_cents=0)
    context = build_context(q, Results(), "planning")
    assert {"origin", "start", "end", "adults", "flights", "stays", "weather"} <= set(
        context.unknown
    )
    # Zero is a value, not a gap.
    assert context.constraints["budget_cents"] == 0
    state = run(REFERENCE)
    state.results.activities.weather = []
    assert build_context(state.request, state.results, "planning").unknown == ["weather"]


def test_only_sourced_excerpts_of_the_destination():
    q = Request(**REFERENCE)
    mixed = retrieve("Roman Empire", "Rome") + retrieve("beaches", "Barcelona")
    context = build_context(q, Results(), "activities", mixed)
    assert context.excerpts and {e.city for e in context.excerpts} == {"Rome"}
    prompt = json.loads(context.to_prompt())
    assert all("wikivoyage.org" in e["url"] and e["license"] for e in prompt["excerpts"])


def test_unknown_skill():
    with pytest.raises(ValueError, match="Unknown skill"):
        build_context(Request(), Results(), "payment")
