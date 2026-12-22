from datetime import date

import pytest
from streamlit.testing.v1 import AppTest

from travelagent.__main__ import REFERENCE
from travelagent.catalogue import rows, snapshot_registry
from travelagent.collect_offers import ROUTES, Client, parse_hotels
from travelagent.harness import run


@pytest.mark.parametrize("city", ROUTES)
def test_snapshots(city):
    tools = snapshot_registry()
    q = dict(REFERENCE, destination=city)
    state = run(dict(q, intent="activities"), tools=tools)
    assert state.status == "ok"
    assert not state.results.activities.weather
    free = {r["name"] for r in rows("places", city) if r["fee"] == "no"}
    assert all(a.name in free for a in state.results.activities.options)
    assert next(rows("wiki", city))["text"]
    assert next(rows("airbnb", city))["accommodates"]
    day = date.fromisoformat(next(rows("weather", city))["day"])
    from datetime import timedelta

    weather = run(dict(q, intent="activities", start=day, end=day + timedelta(days=1)), tools=tools)
    assert len(weather.results.activities.weather) == 2
    assert run(dict(q, intent="transport", adults=3), tools=tools).status == "failed"


def test_hotel_total():
    items = parse_hotels(
        {
            "properties": [
                {"name": "Test", "total_rate": {"extracted_lowest": 301}},
                {"name": "Absent"},
                {
                    "name": "Tax",
                    "total_rate": {"extracted_after_taxes_fees": 400, "extracted_lowest": 350},
                },
            ]
        },
        "Rome",
    )
    assert [s.nightly_cents for s in items] == [7525, 10000]
    assert items[0].source.kind == "estimated"


@pytest.mark.parametrize("city", ROUTES)
def test_archived_trip(city):
    state = run(dict(REFERENCE, destination=city), tools=snapshot_registry())
    assert state.status == "ok"
    assert state.plan.flight.source.kind == "historical"
    assert state.plan.stay.source.kind in ("estimated", "historical")
    assert state.plan.budget.transport_cents == 2 * state.plan.flight.roundtrip_cents
    assert state.plan.budget.accommodation_cents == 4 * state.plan.stay.nightly_cents
    assert state.plan.budget.total_cents <= REFERENCE["budget_cents"]


def test_no_key_in_error(monkeypatch):
    client = Client("dummy-secret")

    def fail(url, timeout):
        raise OSError(url)

    monkeypatch.setattr(client.opener, "open", fail)
    with pytest.raises(RuntimeError) as error:
        client.remaining()
    assert "dummy-secret" not in str(error.value)


def test_cap(monkeypatch):
    client = Client("dummy")
    monkeypatch.setattr(client, "remaining", lambda: 1)
    with pytest.raises(RuntimeError):
        client.search()
    assert client.calls == 0
    client.calls = 9
    monkeypatch.setattr(client, "remaining", lambda: 250)
    with pytest.raises(RuntimeError):
        client.search()


def test_collected_ui(tmp_path, monkeypatch):
    monkeypatch.setenv("TRAVEL_DB", str(tmp_path / "local.db"))
    app = AppTest.from_file("../app.py", default_timeout=30).run()
    app.radio[0].set_value("Collected data").run()
    app.radio[1].set_value("Explore detailed offers and activities").run()
    app.selectbox[0].select("Activities")
    app.button[0].click().run()
    assert not app.exception
    assert len(app.dataframe) >= 3
