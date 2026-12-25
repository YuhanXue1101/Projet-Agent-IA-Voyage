import re

from ..models import Activities, Activity, State
from ..tools import Runner

# OpenStreetMap has no history or food category, but the place names often say it.
# Each stem matches the start of a word in English, Italian, Spanish, Catalan or Portuguese.
NAME_STEMS = {
    "history": "histor|històr|histór|storic|storia|antic|antiq|archeo|archaeo|arqueo|templ"
    "|napoleon|repubblic|republic|república",
    "gastronomy": "gastronom|food|cucina|cuina|cocina|cozinha|market|mercat|mercad|wine|vino|vinho",
}


def matched_interests(activity: Activity, interests: list[str]) -> int:
    """Count the interests found in the category or the name. The category never changes."""
    name = activity.name.casefold()
    return sum(
        interest == activity.category
        or (interest in NAME_STEMS and bool(re.search(rf"\b(?:{NAME_STEMS[interest]})", name)))
        for interest in set(interests)
    )


def run(state: State, runner: Runner):
    q = state.request
    data = runner.call("activities", q)
    options = [
        a
        for a in data.options
        if a.city == q.destination
        and (a.indoor or not q.preferences.indoor_only)
        and (
            q.intent == "planning"
            or q.budget_cents is None
            or a.admission_cents * q.adults <= q.budget_cents
        )
    ]
    options.sort(key=lambda a: -matched_interests(a, q.preferences.interests))
    state.results.activities = Activities(
        options=options,
        weather=[w for w in data.weather if w.city == q.destination and q.start <= w.day <= q.end],
    )
