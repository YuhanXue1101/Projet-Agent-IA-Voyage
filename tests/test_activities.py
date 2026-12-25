from dataclasses import replace

from travelagent.__main__ import REFERENCE
from travelagent.catalogue import snapshot_registry
from travelagent.harness import run
from travelagent.models import Request
from travelagent.offline import activities
from travelagent.skills.activities import matched_interests
from travelagent.tools import registry

SEARCH = REFERENCE | {"intent": "activities", "budget_cents": None}


def without_weather(q):
    return activities(q).model_copy(update={"weather": []})


def test_indoor_only():
    state = run(SEARCH | {"preferences": {"indoor_only": True}})
    options = state.results.activities.options
    assert state.status == "ok"
    assert len(options) == 3
    assert all(a.indoor for a in options)


def test_interests_come_first_without_excluding():
    state = run(SEARCH | {"preferences": {"interests": ["nature"]}})
    options = state.results.activities.options
    assert options[0].category == "nature"
    assert len(options) == 5


def test_zero_budget_is_a_known_value():
    state = run(SEARCH | {"budget_cents": 0})
    assert [a.name for a in state.results.activities.options] == ["Gardens"]


def test_rainy_days_are_indoor():
    state = run(REFERENCE)
    rainy = {w.day for w in state.results.activities.weather if w.rain}
    planned = [d for d in state.plan.days if d.day in rainy]
    assert len(planned) == 2
    assert all(d.activity.indoor for d in planned)


def test_missing_weather_stays_unknown():
    tools = registry()
    tools["activities"] = replace(tools["activities"], fetch=without_weather)
    state = run(REFERENCE, tools=tools)
    assert state.status == "ok"
    assert state.results.activities.weather == []
    assert len(state.results.activities.options) == 5


def test_interests_rank_collected_places():
    q = SEARCH | {"preferences": {"interests": ["history"]}}
    options = run(q, tools=snapshot_registry()).results.activities.options
    found = [matched_interests(a, ["history"]) for a in options]
    assert found[0] == 1 and found == sorted(found, reverse=True)
    # Ranking only: the provider's categories stay as collected.
    assert {a.category for a in options} == {"culture", "nature"}


def test_name_match_needs_the_start_of_a_word():
    place = activities(Request(**REFERENCE)).options[3]
    romantic = place.model_copy(update={"name": "Romantic garden"})
    assert matched_interests(romantic, ["history"]) == 0
    assert matched_interests(romantic, ["history", "nature"]) == 1
