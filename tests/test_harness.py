from dataclasses import replace

import pytest

from evaluation.replay import cases, replay, timeout
from travelagent.__main__ import REFERENCE
from travelagent.harness import run
from travelagent.offline import flights
from travelagent.tools import Limits, registry


@pytest.mark.parametrize("case", cases(), ids=lambda case: case["id"])
def test_dev(case):
    result = replay(case)
    assert result["observed"] == case["expected"]


def test_reference():
    state = run(REFERENCE)
    plan = state.plan
    assert plan.budget.model_dump() == {
        "transport_cents": 24000,
        "accommodation_cents": 36000,
        "activities_cents": 13600,
    }
    assert plan.budget.total_cents == 73600
    assert len(plan.days) == 5
    assert {d.activity.category for d in plan.days} >= set(REFERENCE["preferences"]["interests"])
    for day, w in zip(plan.days, state.results.activities.weather, strict=True):
        assert day.day == w.day
        assert not w.rain or day.activity.indoor


def test_boundary():
    assert run(REFERENCE | {"budget_cents": 59999}).issue.code == "budget"
    assert run(REFERENCE | {"budget_cents": 60000}).plan.budget.total_cents == 60000


def test_constraints():
    state = run(REFERENCE | {"intent": "activities", "preferences": {"indoor_only": True}})
    assert all(a.indoor for a in state.results.activities.options)
    assert state.results.stays is None and state.results.flights is None
    assert run(REFERENCE | {"intent": "transport", "budget_cents": 23999}).issue.code == "no_match"
    assert (
        run(REFERENCE | {"intent": "accommodation", "budget_cents": 35999}).issue.code == "no_match"
    )
    assert run(REFERENCE | {"end": "2027-05-15"}).issue.code == "no_match"


def test_recovery():
    tools = registry()
    attempts = iter([timeout, flights])
    tools["transport"] = replace(tools["transport"], fetch=lambda q: next(attempts)(q))
    state = run(REFERENCE, tools=tools)
    assert state.status == "ok"
    assert [e.outcome for e in state.trace if e.attempt] == ["transient", "ok", "ok", "ok"]


def test_limits(monkeypatch):
    monkeypatch.setenv("TRAVEL_MAX_CALLS", "1")
    state = run(REFERENCE)
    assert state.issue.code == "limit"
    assert len([e for e in state.trace if e.attempt]) == 1
    assert run(REFERENCE, tools={}).issue.code == "denied"


def test_bad_provider():
    tools = registry()
    tools["transport"] = replace(tools["transport"], fetch=lambda q: [{"amount": -3}])
    state = run(REFERENCE, tools=tools, limits=Limits(retries=3))
    assert state.issue.code == "invalid_output"
    assert len([e for e in state.trace if e.attempt]) == 1
