from ..models import Activities, State
from ..tools import Runner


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
    options.sort(key=lambda a: a.category not in q.preferences.interests)
    state.results.activities = Activities(
        options=options,
        weather=[w for w in data.weather if w.city == q.destination and q.start <= w.day <= q.end],
    )
