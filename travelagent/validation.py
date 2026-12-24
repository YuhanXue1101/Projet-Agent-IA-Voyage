"""Independent itinerary checks. Never import the planner here.

Every amount is recomputed from the selected offers in integer euro cents, so a planner bug
cannot hide behind its own totals.
"""

from datetime import date, time, timedelta
from typing import NamedTuple

from .models import Flight, Plan, Request, Results

# A visit needs a landing by 17:00 on arrival day and a return flight from 12:00 on the last day.
LATEST_ARRIVAL = time(17)
EARLIEST_RETURN = time(12)


class Check(NamedTuple):
    name: str
    ok: bool
    detail: str


def euros(cents: int) -> str:
    return f"{cents // 100:,}.{cents % 100:02d} €"


def blocked_days(flight: Flight) -> dict[date, str]:
    """Travel days on which the flight times leave no room for a visit."""
    # The return departure carries the destination's UTC offset.
    landing = (flight.outbound + timedelta(minutes=flight.minutes_each_way)).astimezone(
        flight.inbound.tzinfo
    )
    days = {}
    if landing.date() > flight.outbound.date() or landing.time() > LATEST_ARRIVAL:
        days[flight.outbound.date()] = f"Late arrival, landing around {landing:%H:%M}"
    if flight.inbound.time() < EARLIEST_RETURN:
        days[flight.inbound.date()] = f"Early return flight at {flight.inbound:%H:%M}"
    return days


def minimum_budget(q: Request, results: Results) -> int | None:
    """Cheapest flight and stay for the group, before any paid visit."""
    if not results.flights or not results.stays:
        return None
    fare = min(f.roundtrip_cents for f in results.flights)
    rate = min(s.nightly_cents for s in results.stays)
    return fare * q.adults + rate * (q.end - q.start).days


def check_plan(q: Request, results: Results, plan: Plan) -> list[Check]:
    """Compare a complete plan with the request and the search results it came from."""
    flight, stay, budget = plan.flight, plan.stay, plan.budget
    visits = [(d.day, d.activity) for d in plan.days if d.activity]
    nights = (q.end - q.start).days
    expected_days = [q.start + timedelta(days=i) for i in range(nights + 1)]
    forecast = results.activities.weather if results.activities else []
    rainy = {w.day for w in forecast if w.rain}
    blocked = blocked_days(flight)

    known = (
        flight in (results.flights or [])
        and stay in (results.stays or [])
        and all(results.activities and a in results.activities.options for _, a in visits)
    )
    cities = {flight.city, stay.city, *(a.city for _, a in visits)}
    dates = (
        flight.outbound.date() == q.start
        and flight.inbound.date() == q.end
        and stay.start <= q.start
        and stay.end >= q.end
    )
    names = [a.name for _, a in visits]
    wet = [day for day, a in visits if day in rainy and not a.indoor]
    outdoor = [a.name for _, a in visits if not a.indoor]
    clashes = [day for day, _ in visits if day in blocked]

    transport = flight.roundtrip_cents * q.adults
    lodging = stay.nightly_cents * nights
    admissions = sum(a.admission_cents * q.adults for _, a in visits)
    total = transport + lodging + admissions
    declared = (budget.transport_cents, budget.accommodation_cents, budget.activities_cents)

    return [
        Check("Offers", known, "Every item comes from the search results"),
        Check(
            "Route",
            flight.origin == q.origin and cities == {q.destination},
            f"{q.origin} to {q.destination}",
        ),
        Check("Dates", dates, f"{q.start} to {q.end}, {nights} nights"),
        Check("Capacity", stay.capacity >= q.adults, f"{stay.capacity} places, {q.adults} adults"),
        Check(
            "Calendar",
            [d.day for d in plan.days] == expected_days,
            f"{len(plan.days)} of {len(expected_days)} days listed in order",
        ),
        Check("Unique visits", len(set(names)) == len(names), f"{len(names)} visits"),
        Check(
            "Rain",
            not wet,
            f"{len(wet)} outdoor visits on {len(rainy)} rainy days"
            if forecast
            else "No forecast for these dates, rain not checked",
        ),
        Check(
            "Indoor only",
            not (q.preferences.indoor_only and outdoor),
            f"{len(outdoor)} outdoor visits" if q.preferences.indoor_only else "Not requested",
        ),
        Check("Flight times", not clashes, f"{len(clashes)} visits clash with flight times"),
        Check(
            "Costs",
            declared == (transport, lodging, admissions),
            f"Recomputed group total {euros(total)}",
        ),
        Check(
            "Budget",
            q.budget_cents is not None and total <= q.budget_cents,
            f"{euros(total)} of {euros(q.budget_cents)}"
            if q.budget_cents is not None
            else "No ceiling given",
        ),
    ]
