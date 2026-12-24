from datetime import date

import streamlit as st
from pydantic import ValidationError

from travelagent.calendar_prices import calendar_rows, comparisons, hotel_totals
from travelagent.catalogue import DATA, rows, snapshot_registry
from travelagent.harness import run
from travelagent.may import LENGTHS, ROUTES
from travelagent.models import Event, State
from travelagent.skills.planning import free_day_reason
from travelagent.store import save
from travelagent.validation import check_plan, euros, minimum_budget


def execute(request: dict, snapshot: bool, approval: str | None = None):
    """Run once, save once and keep the outcome across Streamlit reruns."""
    state = run(request, tools=snapshot_registry() if snapshot else None)
    if approval:
        state.trace.insert(0, Event(step="approval.budget", outcome=approval))
    st.session_state.result = {"state": state, "id": save(state), "snapshot": snapshot}


def approve(ceiling_cents: int):
    """Relax only the budget, and only after a click. The refused run stays in SQLite."""
    result = st.session_state.result
    request = result["state"].request.model_dump()
    execute(request | {"budget_cents": ceiling_cents}, result["snapshot"], "approved")


def keep_budget():
    st.session_state.result["kept"] = True


def show_constraints(state: State):
    q = state.request
    interests = ", ".join(q.preferences.interests) or "none"
    values = {
        "Destination": q.destination or "Not specified",
        "Dates": f"{q.start} to {q.end}" if q.start and q.end else "Not specified",
        "Adults": str(q.adults or "Not specified"),
        "Group budget": euros(q.budget_cents) if q.budget_cents is not None else "Not specified",
        "Indoor only": "Yes, mandatory" if q.preferences.indoor_only else "No",
        "Interests": f"{interests} (soft preference)",
    }
    st.subheader("Your constraints")
    st.table([{"Constraint": k, "Value": v} for k, v in values.items()])


def show_sources(items: list):
    """One row per distinct source, so prices can be traced back to a dated capture."""
    seen = {}
    for role, item in items:
        source = item.source
        row = (role, source.kind, source.provider, f"{source.as_of:%Y-%m-%d}")
        seen.setdefault(row, item.name)
    st.subheader("Sources")
    st.table(
        [
            {"Used for": role, "Example": name, "Type": kind, "Provider": provider, "As of": day}
            for (role, kind, provider, day), name in seen.items()
        ]
    )


def show_budget_approval(state: State, kept: bool):
    minimum = minimum_budget(state.request, state.results)
    if minimum is None:
        return
    if kept:
        st.info("Original budget kept. No new search was run.")
        return
    st.write(
        f"The cheapest flight and stay need **{euros(minimum)}**, "
        f"{euros(minimum - state.request.budget_cents)} above your ceiling. "
        "The agent never raises a budget without your approval."
    )
    left, right = st.columns(2)
    left.button(f"Approve {euros(minimum)}", on_click=approve, args=(minimum,))
    right.button("Keep my budget", on_click=keep_budget)


def show_plan(state: State):
    plan, q = state.plan, state.request
    b = plan.budget
    left, right = st.columns(2)
    left.metric("Group total", f"{b.total_cents / 100:.2f} €")
    right.metric("Left in budget", f"{(q.budget_cents - b.total_cents) / 100:.2f} €")
    st.caption("Excludes meals and local travel. Check opening hours before visiting.")
    st.table(
        [
            {"Item": label, "Group (€)": f"{value / 100:.2f}"}
            for label, value in [
                (f"Flight {plan.flight.name}", b.transport_cents),
                (plan.stay.name, b.accommodation_cents),
                ("Activities", b.activities_cents),
            ]
        ]
    )
    free = sum(d.activity is None for d in plan.days)
    weather = {w.day: w for w in state.results.activities.weather}
    st.subheader("Itinerary")
    st.caption(f"{len(plan.days)} days · {len(plan.days) - free} visits · {free} free days")
    itinerary = []
    for day in plan.days:
        a, w = day.activity, weather.get(day.day)
        itinerary.append(
            {
                "Day": f"{day.day:%a %d %b}",
                "Plan": a.name if a else "Free day",
                "Details": f"{a.category}, {'indoor' if a.indoor else 'outdoor'}"
                if a
                else free_day_reason(state, day),
                "Weather": f"{'Rain' if w.rain else 'Dry'}, {w.temperature_c:.0f} °C"
                if w
                else "No forecast",
                "Group (€)": f"{a.admission_cents * q.adults / 100:.2f}" if a else "0.00",
            }
        )
    st.table(itinerary)
    checks = check_plan(q, state.results, plan)
    st.subheader("Independent checks")
    st.caption(f"{sum(c.ok for c in checks)} of {len(checks)} checks passed")
    st.table(
        [
            {"Check": c.name, "Result": "✓ Pass" if c.ok else "✗ Fail", "Detail": c.detail}
            for c in checks
        ]
    )
    visits = [("Activities", d.activity) for d in plan.days if d.activity]
    show_sources([("Flight", plan.flight), ("Accommodation", plan.stay), *visits])


def show_search(state: State):
    q, r = state.request, state.results
    for f in r.flights or []:
        st.write(f"{f.name} · {f.roundtrip_cents * q.adults / 100:.2f} € for the group")
    nights = (q.end - q.start).days
    for s in r.stays or []:
        st.write(f"{s.name} · {s.nightly_cents * nights / 100:.2f} € for the stay")
    visits = r.activities.options if r.activities else []
    for a in visits:
        st.write(f"{a.name} · {a.admission_cents * q.adults / 100:.2f} € for the group")
    show_sources(
        [("Flight", f) for f in r.flights or []]
        + [("Accommodation", s) for s in r.stays or []]
        + [("Activities", a) for a in visits]
    )


def show_trace(state: State):
    with st.expander("Execution trace", expanded=True):
        calls = sum(e.attempt is not None for e in state.trace)
        st.caption(f"{calls} tool attempts, failures included")
        st.table(
            [
                {
                    "Order": i,
                    "Step": e.step,
                    "Attempt": str(e.attempt) if e.attempt else "",
                    "Outcome": e.outcome,
                }
                for i, e in enumerate(state.trace, 1)
            ]
        )
    with st.expander("JSON results and sources"):
        st.json(state.model_dump(mode="json"))


def show_datasets(state: State):
    q = state.request
    city = q.destination
    for kind, task in (("flights", "transport"), ("hotels", "accommodation")):
        if (
            q.intent in ("planning", task)
            and not (DATA / "offers" / f"{city}-{kind}.json").exists()
        ):
            st.warning(f"No local {kind} snapshot for {city}. See docs/DATA_SOURCES.md.")
    if q.intent in ("planning", "activities") and not (
        state.results.activities and state.results.activities.weather
    ):
        st.caption("No forecast used for these dates.")
    with st.expander("City guide and local datasets"):
        guide = next(rows("wiki", city))
        st.text(guide["text"])
        st.link_button("Wikivoyage contributors · CC BY-SA", guide["url"])
        st.caption("© OpenStreetMap contributors · ODbL · https://www.openstreetmap.org/copyright")
        st.dataframe(list(rows("places", city)))
        st.caption("Open-Meteo · CC BY 4.0 · Archived forecast, not observed weather")
        st.dataframe(list(rows("weather", city)))
        listings = []
        count = 0
        for count, listing in enumerate(rows("airbnb", city), 1):
            if count <= 100:
                listings.append(listing)
        st.caption(
            f"Inside Airbnb · CC BY 4.0 · {count:,} historical listings. Showing the first 100. "
            "Raw prices are excluded from the budget."
        )
        st.dataframe(listings)


st.set_page_config(page_title="TravelAgent", page_icon="🧭")
st.title("TravelAgent")
mode = st.radio("Local data", ["Simulation", "Collected data"], horizontal=True)
snapshot = mode == "Collected data"
if snapshot:
    task = st.radio(
        "What would you like to do?",
        ["Compare May prices", "Explore detailed offers and activities"],
        horizontal=True,
    )
if snapshot and task == "Compare May prices":
    st.caption("Paris CDG · Two adults · EUR · Archived prices · No network calls")
    left, right = st.columns(2)
    city = left.selectbox("Destination", list(ROUTES))
    nights = right.selectbox("Nights", LENGTHS, index=1)
    prices = comparisons(city, nights)
    st.info(
        "Calendar estimates combine a return fare and one hotel's separate nightly prices. "
        "Taxes may be extra. Availability for the full stay is unconfirmed. "
        "Missing nights leave the total blank. Flight times are unavailable."
    )
    if not prices:
        st.warning("No fares for this trip length.")
        st.stop()
    complete = [r for r in prices if r["total_cents"] is not None]
    best = min(complete, key=lambda r: r["total_cents"]) if complete else prices[0]
    selected = st.selectbox(
        "Departure date", [r["departure"] for r in prices], index=prices.index(best)
    )
    chosen = next(r for r in prices if r["departure"] == selected)
    st.subheader(f"{selected:%d %b} – {chosen['return']:%d %b %Y}")
    a, b, c = st.columns(3)
    for column, title, key in [
        (a, "Return flights", "flight_cents"),
        (b, "Hotel", "stay_cents"),
        (c, "Estimated group total", "total_cents"),
    ]:
        value = chosen[key]
        column.metric(title, f"€{value / 100:,.2f}" if value is not None else "Unavailable")
    if chosen["hotel"]:
        st.caption(f"Lowest complete stay · {chosen['hotel']}")
    st.subheader("Compare May departures")
    st.caption(
        f"{len(complete)} of {len(prices)} departures have a complete hotel estimate. Prices exclude meals, activities and local transport."
    )
    st.dataframe(
        [
            {
                "Departure": r["departure"],
                "Return": r["return"],
                "Flight (€)": r["flight_cents"] / 100,
                "Hotel": r["hotel"],
                "Stay (€)": r["stay_cents"] / 100 if r["stay_cents"] is not None else None,
                "Total (€)": r["total_cents"] / 100 if r["total_cents"] is not None else None,
            }
            for r in prices
        ],
        hide_index=True,
    )
    with st.expander("Compare hotels for the selected dates"):
        options = hotel_totals(calendar_rows(city, "hotels"), selected, chosen["return"])
        if options:
            st.dataframe(
                [{"Hotel": name, "Stay (€)": value / 100} for value, name in options],
                hide_index=True,
            )
        else:
            st.write("No hotel covers every night.")
    with st.expander("Historical May weather"):
        st.caption("Open-Meteo · CC BY 4.0 · May 2022–2026 reanalysis, not a 2027 forecast.")
        st.dataframe(list(rows("climate", city)), hide_index=True)
    st.stop()
st.caption("From Paris · Sample dates May 10–14, 2027 · No network calls")
if snapshot:
    st.info(
        "Detailed quotes for 2 adults, May 10–14, 2027. For other departure dates, select Compare May prices. Hotel taxes may be extra. "
        "Check prices and availability before booking. Only explicitly free visits are budgeted."
    )
choices = {
    "Full trip": "planning",
    "Round-trip flight": "transport",
    "Accommodation": "accommodation",
    "Activities": "activities",
}
with st.form("trip"):
    left, right = st.columns(2)
    intent = left.selectbox("Search", choices.keys())
    city = right.selectbox("Destination", ["Rome", "Barcelona", "Lisbon", "Not specified"])
    start = left.date_input("Departure", date(2027, 5, 10))
    end = right.date_input("Return", date(2027, 5, 14))
    adults = left.number_input("Adults", 1, 20, 2)
    euros_input = right.number_input("Group budget (€)", 0, value=1000)
    tags = ["history", "culture", "gastronomy", "nature"]
    interests = st.multiselect("Interests", tags, default=tags[:3])
    indoor = st.checkbox("Indoor activities only")
    submit = st.form_submit_button("Search", type="primary")

if submit:
    st.session_state.pop("result", None)
    try:
        execute(
            {
                "intent": choices[intent],
                "origin": "Paris",
                "destination": None if city == "Not specified" else city,
                "start": start,
                "end": end,
                "adults": adults,
                "budget_cents": euros_input * 100,
                "preferences": {"interests": interests, "indoor_only": indoor},
            },
            snapshot,
        )
    except (ValidationError, ValueError) as error:
        st.error(str(error))
        st.stop()

result = st.session_state.get("result")
if result and result["snapshot"] == snapshot:
    state = result["state"]
    label = "Archived data" if snapshot else "All data is synthetic."
    st.caption(f"Local run #{result['id']} · {label}")
    if state.issue:
        st.warning(state.issue.message + " " + ", ".join(state.issue.missing))
        if state.issue.code == "budget":
            show_budget_approval(state, result.get("kept", False))
    elif state.plan:
        show_plan(state)
    else:
        show_search(state)
    show_constraints(state)
    show_trace(state)
    if snapshot and state.request.destination:
        show_datasets(state)
