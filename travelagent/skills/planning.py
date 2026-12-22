from datetime import timedelta

from ..models import Budget, Day, Plan, State
from ..tools import Failure, Runner


def run(state: State, runner: Runner):
    q, r = state.request, state.results
    flight, stay = r.flights[0], r.stays[0]
    nights = (q.end - q.start).days
    budget = Budget(
        transport_cents=flight.roundtrip_cents * q.adults,
        accommodation_cents=stay.nightly_cents * nights,
        activities_cents=0,
    )
    if budget.total_cents > q.budget_cents:
        raise Failure(
            "budget",
            f"Flights and accommodation cost at least {budget.total_cents / 100:.2f} € for the group.",
        )
    options = r.activities.options.copy()
    rainy = {w.day for w in r.activities.weather if w.rain}
    days = []
    for i in range(nights + 1):
        day = q.start + timedelta(days=i)
        # Keep enough indoor options for the remaining wet days.
        reserve = sum(a.indoor for a in options) <= sum(d > day for d in rainy)
        candidates = sorted(options, key=lambda a: reserve and a.indoor)
        choice = next(
            (
                a
                for a in candidates
                if (day not in rainy or a.indoor)
                and budget.total_cents + a.admission_cents * q.adults <= q.budget_cents
            ),
            None,
        )
        if choice:
            options.remove(choice)
            budget.activities_cents += choice.admission_cents * q.adults
        days.append(Day(day=day, activity=choice))
    state.plan = Plan(flight=flight, stay=stay, days=days, budget=budget)
