from datetime import timedelta

from ..models import Budget, Day, Event, Plan, State
from ..tools import Failure, Runner
from ..validation import blocked_days, check_plan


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
    blocked = blocked_days(flight)
    rainy = {w.day for w in r.activities.weather if w.rain}
    days = []
    for i in range(nights + 1):
        day = q.start + timedelta(days=i)
        if day in blocked:
            days.append(Day(day=day))
            continue
        # Keep enough indoor options for the remaining wet days.
        reserve = sum(a.indoor for a in options) <= sum(d > day for d in rainy - set(blocked))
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
    plan = Plan(flight=flight, stay=stay, days=days, budget=budget)
    failed = [c.name for c in check_plan(q, r, plan) if not c.ok]
    state.trace.append(Event(step="check.plan", outcome="error" if failed else "ok"))
    if failed:
        raise Failure("invalid_plan", f"The itinerary failed final checks: {', '.join(failed)}.")
    state.plan = plan


def free_day_reason(state: State, free: Day) -> str:
    """Explain an empty day of a finished plan from the visits left unused."""
    blocked = blocked_days(state.plan.flight)
    if free.day in blocked:
        return blocked[free.day]
    used = [d.activity for d in state.plan.days if d.activity]
    unused = [a for a in state.results.activities.options if a not in used]
    if not unused:
        return "No matching visit left"
    rain = any(w.rain and w.day == free.day for w in state.results.activities.weather)
    if rain and not any(a.indoor for a in unused):
        return "Rain forecast and no indoor visit left"
    return "Remaining visits exceed the budget"
