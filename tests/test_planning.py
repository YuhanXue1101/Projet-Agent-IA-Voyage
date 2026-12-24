import ast
from datetime import date, timedelta
from pathlib import Path

import pytest

from travelagent.__main__ import REFERENCE
from travelagent.catalogue import snapshot_registry
from travelagent.harness import run
from travelagent.models import Weather
from travelagent.skills import planning
from travelagent.skills.planning import free_day_reason
from travelagent.tools import Failure
from travelagent.validation import blocked_days, check_plan, minimum_budget


@pytest.fixture
def state():
    """A fresh finished run. Tests edit this copy, never the shared catalogue."""
    return run(REFERENCE).model_copy(deep=True)


def failed(state):
    return {c.name for c in check_plan(state.request, state.results, state.plan) if not c.ok}


def replan(state):
    state.plan, state.trace = None, []
    planning.run(state, runner=None)
    return state.plan


def test_reference_passes_and_is_traced(state):
    assert failed(state) == set()
    steps = [(e.step, e.outcome) for e in state.trace]
    assert steps[-2:] == [("check.plan", "ok"), ("finish", "ok")]


def test_validator_does_not_import_the_planner():
    tree = ast.parse(Path("travelagent/validation.py").read_text(encoding="utf-8"))
    modules = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert modules == {"datetime", "typing", "models"}


def drop_day(s):
    s.plan.days.pop()


def swap_days(s):
    s.plan.days.reverse()


def repeat_visit(s):
    s.plan.days[2].activity = s.plan.days[0].activity


def wet_visit(s):
    s.plan.days[0].activity, s.plan.days[1].activity = (
        s.plan.days[1].activity,
        s.plan.days[0].activity,
    )


def require_indoor(s):
    s.request.preferences.indoor_only = True


def hide_cost(s):
    s.plan.budget.accommodation_cents -= 1


def lower_ceiling(s):
    s.request.budget_cents = 73599


def crowd(s):
    s.request.adults = 3


def invent_price(s):
    s.plan.flight = s.plan.flight.model_copy(update={"roundtrip_cents": 11999})


def other_city(s):
    s.plan.stay.city = "Lisbon"


def other_dates(s):
    s.request.end = date(2027, 5, 13)


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        (drop_day, {"Calendar", "Costs"}),
        (swap_days, {"Calendar"}),
        (repeat_visit, {"Unique visits", "Costs"}),
        (wet_visit, {"Rain"}),
        (require_indoor, {"Indoor only"}),
        (hide_cost, {"Costs"}),
        (lower_ceiling, {"Budget"}),
        (crowd, {"Capacity", "Costs"}),
        (invent_price, {"Offers", "Costs"}),
        (other_dates, {"Dates", "Calendar", "Costs"}),
    ],
)
def test_corrupted_plan_is_caught(state, change, expected):
    change(state)
    assert failed(state) == expected


def test_wrong_city_is_caught(state):
    other_city(state)
    assert "Route" in failed(state)


def test_incompatible_offer_blocks_the_plan(state):
    state.results.stays[0].capacity = 1
    with pytest.raises(Failure) as error:
        replan(state)
    assert error.value.code == "invalid_plan"
    assert "Capacity" in str(error.value)
    assert state.plan is None
    assert (state.trace[-1].step, state.trace[-1].outcome) == ("check.plan", "error")


@pytest.mark.parametrize(
    ("ceiling", "total", "free"),
    [
        (60000, 60000, 4),  # Flight and stay only, plus the free gardens.
        (61999, 60000, 4),  # The cheapest paid visit costs 2,000 cents for two.
        (62000, 62000, 3),
        (73600, 73600, 0),
        (73599, 71600, 1),
    ],
)
def test_exact_ceilings(ceiling, total, free):
    plan = run(REFERENCE | {"budget_cents": ceiling}).plan
    assert plan.budget.total_cents == total
    assert sum(d.activity is None for d in plan.days) == free


def test_infeasible_budget_keeps_results_and_minimum():
    state = run(REFERENCE | {"budget_cents": 59999})
    assert state.issue.code == "budget"
    assert state.plan is None
    assert minimum_budget(state.request, state.results) == 60000
    assert run(REFERENCE | {"budget_cents": 60000}).status == "ok"


def test_minimum_is_unknown_without_offers():
    state = run(REFERENCE | {"adults": 5})
    assert state.issue.code == "no_match"
    assert minimum_budget(state.request, state.results) is None


def test_rain_without_indoor_options(state):
    activities = state.results.activities
    outdoor = [a for a in activities.options if not a.indoor]
    extra = [outdoor[0].model_copy(update={"name": f"Walk {i}"}) for i in range(3)]
    activities.options = outdoor + extra
    plan = replan(state)
    rainy = {w.day for w in activities.weather if w.rain}
    assert all(d.activity is None for d in plan.days if d.day in rainy)
    assert free_day_reason(state, plan.days[1]) == "Rain forecast and no indoor visit left"


def test_all_rainy_and_missing_weather(state):
    template = state.results.activities.weather[0].model_dump()
    days = [state.request.start + timedelta(days=i) for i in range(5)]
    state.results.activities.weather = [
        Weather(**(template | {"day": d, "rain": True})) for d in days
    ]
    assert all(d.activity.indoor for d in replan(state).days if d.activity)
    state.results.activities.weather = []
    assert all(d.activity for d in replan(state).days)
    checks = {c.name: c for c in check_plan(state.request, state.results, state.plan)}
    assert "not checked" in checks["Rain"].detail


def test_free_day_reasons(state):
    state.results.activities.options = state.results.activities.options[:1]
    replan(state)
    empty = next(d for d in state.plan.days if d.activity is None)
    assert free_day_reason(state, empty) == "No matching visit left"
    tight = run(REFERENCE | {"budget_cents": 60000})
    dry = next(d for d in tight.plan.days if d.activity is None)
    assert free_day_reason(tight, dry) == "Remaining visits exceed the budget"


@pytest.mark.parametrize(
    ("outbound", "inbound", "expected"),
    [
        ("2027-05-10T14:55:00+02:00", "2027-05-14T12:00:00+02:00", []),
        ("2027-05-10T14:56:00+02:00", "2027-05-14T11:59:00+02:00", [10, 14]),
        ("2027-05-10T15:55:00+02:00", "2027-05-14T12:00:00+01:00", []),  # Lisbon is an hour behind.
        ("2027-05-10T23:30:00+02:00", "2027-05-14T19:00:00+02:00", [10]),
    ],
)
def test_flight_times(state, outbound, inbound, expected):
    raw = state.plan.flight.model_dump(mode="json")
    raw |= {"outbound": outbound, "inbound": inbound}
    flight = type(state.plan.flight).model_validate(raw)
    assert [d.day for d in blocked_days(flight)] == expected
    state.results.flights = [flight]
    state.results.activities.weather = []
    plan = replan(state)
    assert [d.day.day for d in plan.days if d.activity is None] == expected
    if expected:
        plan.days[0].activity = state.results.activities.options[-1]
        assert "Flight times" in failed(state)


def test_collected_lisbon_return_at_six():
    state = run(REFERENCE | {"destination": "Lisbon"}, tools=snapshot_registry())
    assert state.plan.flight.inbound.hour == 6
    assert state.plan.days[-1].activity is None
    assert "Early return" in free_day_reason(state, state.plan.days[-1])
