import pytest

from travelagent import offline
from travelagent.__main__ import REFERENCE
from travelagent.catalogue import archived_stays
from travelagent.harness import run
from travelagent.tools import registry

STAY = dict(REFERENCE, intent="accommodation")


@pytest.mark.parametrize(
    ("adults", "budget", "names"),
    [(2, 36000, ["Studio"]), (2, 35999, []), (4, 54000, ["Apartment"]), (5, 100000, [])],
)
def test_whole_property_and_capacity(adults, budget, names):
    state = run(dict(STAY, adults=adults, budget_cents=budget))
    assert [s.name for s in state.results.stays] == names
    if not names:
        assert state.issue.code == "no_match"


def test_dates_and_destination():
    def fetch(q):
        base = offline.stays(q)[0].model_dump(mode="json")
        return [
            dict(base, **change)
            for change in ({"city": "Lisbon"}, {"start": "2027-05-11"}, {"end": "2027-05-13"}, {})
        ]

    state = run(STAY, tools=registry(accommodation=fetch))
    assert [s.name for s in state.results.stays] == ["Studio"]
    assert run(dict(STAY, start="2027-05-12", budget_cents=18000)).status == "ok"


def test_swap_only_stays():
    tools = registry(accommodation=archived_stays)
    assert tools["transport"].fetch is offline.flights
    assert tools["activities"].fetch is offline.activities
    assert run(STAY, tools=tools).results.stays[0].source.kind == "estimated"
    assert run(STAY).results.stays[0].source.kind == "synthetic"
    for change in ({"adults": 1}, {"end": "2027-05-13"}):
        assert run(dict(STAY, **change), tools=tools).issue.code == "no_match"
