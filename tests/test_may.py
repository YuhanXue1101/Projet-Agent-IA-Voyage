from datetime import date

import pytest
from streamlit.testing.v1 import AppTest

from travelagent.calendar_prices import calendar_rows, comparisons, hotel_totals
from travelagent.catalogue import rows
from travelagent.may import LENGTHS, ROUTES, CalendarClient


@pytest.mark.parametrize("city", ROUTES)
def test_may_dates(city):
    for nights in LENGTHS:
        trips = comparisons(city, nights)
        assert [x["departure"] for x in trips] == [date(2027, 5, i) for i in range(1, 32)]
        for trip in trips:
            assert (trip["return"] - trip["departure"]).days == nights
            if trip["stay_cents"] is not None:
                assert trip["total_cents"] == trip["flight_cents"] + trip["stay_cents"]
            else:
                assert trip["total_cents"] is None
    assert len(list(rows("climate", city))) == 155
    assert "en.wikivoyage.org" in next(rows("wiki", city))["url"]
    assert (
        len({r["night"] for r in calendar_rows(city, "hotels") if r["night"].startswith("2027-05")})
        == 31
    )


def test_missing_night_cannot_mix_hotels():
    rates = [
        {"hotel": hotel, "night": night, "adults": "2", "eur_cents": "7000"}
        for hotel, night in [("A", "2027-05-01"), ("B", "2027-05-02")]
    ]
    assert hotel_totals(rates, date(2027, 5, 1), date(2027, 5, 3)) == []


@pytest.mark.parametrize(("monthly", "hourly"), [(10, 0), (200, 49)])
def test_quota(monkeypatch, monthly, hourly):
    client = CalendarClient("dummy")

    def account(path, params):
        assert path == "account.json"
        return {
            "plan_searches_left": monthly,
            "total_searches_left": monthly,
            "this_hour_searches": hourly,
            "last_hour_searches": 0,
            "account_rate_limit_per_hour": 50,
        }

    monkeypatch.setattr(client, "_get", account)
    with pytest.raises(RuntimeError):
        client.search()
    assert client.calls == 0


def test_calendar_ui():
    app = AppTest.from_file("../app.py", default_timeout=30).run()
    app.radio[0].set_value("Collected data").run()
    assert not app.exception
    assert len(app.metric) == 3
    assert len(app.dataframe[0].value) == 31
    app.selectbox[0].select("Lisbon")
    app.selectbox[1].select(31).run()
    app.selectbox[2].select(date(2027, 5, 31)).run()
    assert not app.exception
    assert app.metric[2].value == "Unavailable"
