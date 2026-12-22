import pytest
from pydantic import ValidationError

from travelagent import offline
from travelagent.__main__ import REFERENCE
from travelagent.harness import run
from travelagent.models import Flight, Request, State
from travelagent.store import load, save


@pytest.mark.parametrize(
    "change",
    [
        {"adults": 0},
        {"adults": True},
        {"budget_cents": -1},
        {"budget_cents": 2.5},
        {"destination": "Berlin"},
        {"end": "2027-05-10"},
        {"end": "2027-05-01"},
        {"currency": "USD"},
        {"start": "invalid"},
    ],
)
def test_invalid(change):
    with pytest.raises(ValidationError):
        Request.model_validate(REFERENCE | change)


def test_partial():
    assert Request().intent is None
    state = run({"intent": "transport"})
    assert "origin" in state.issue.missing
    assert len(state.trace) == 1


@pytest.mark.parametrize("city", ["Rome", "Barcelona", "Lisbon"])
def test_catalogue(city):
    q = Request(**(REFERENCE | {"destination": city}))
    data = offline.activities(q)
    items = offline.flights(q) + offline.stays(q) + data.options + data.weather
    assert len(items) == 15
    assert all(x.city == city and x.source.kind == "synthetic" for x in items)
    assert len({w.day for w in data.weather}) == 5
    with pytest.raises(ValidationError):
        Flight.model_validate(items[0].model_dump() | {"outbound": "2027-05-10T09:00:00"})
    state = run(q)
    assert state.plan.budget.total_cents <= q.budget_cents
    assert State.model_validate_json(state.model_dump_json()) == state


def test_sqlite(tmp_path, monkeypatch):
    monkeypatch.setenv("TRAVEL_DB", str(tmp_path / "test.db"))
    first = save(run(REFERENCE))
    second = save(run({}))
    assert load(first) == run(REFERENCE)
    assert load(second).status == "clarify"


@pytest.mark.parametrize("old, city", [("Barcelone", "Barcelona"), ("Lisbonne", "Lisbon")])
def test_legacy_snapshot(old, city):
    state = run(REFERENCE | {"destination": city})
    legacy = (
        state.model_dump_json()
        .replace(city, old)
        .replace("history", "histoire")
        .replace("gastronomy", "gastronomie")
    )
    assert State.model_validate_json(legacy) == state
    assert run(REFERENCE | {"destination": old}) == state


def test_unknown_city_rejected():
    with pytest.raises(ValidationError):
        Request(destination="Unknown")
