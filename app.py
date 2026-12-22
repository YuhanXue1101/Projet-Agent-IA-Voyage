from datetime import date

import streamlit as st
from pydantic import ValidationError

from travelagent.calendar_prices import calendar_rows, comparisons, hotel_totals
from travelagent.catalogue import DATA, rows, snapshot_registry
from travelagent.harness import run
from travelagent.may import LENGTHS, ROUTES
from travelagent.store import save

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
    euros = right.number_input("Group budget (€)", 0, value=1000)
    tags = ["history", "culture", "gastronomy", "nature"]
    interests = st.multiselect("Interests", tags, default=tags[:3])
    indoor = st.checkbox("Indoor activities only")
    submit = st.form_submit_button("Search", type="primary")

if submit:
    try:
        state = run(
            {
                "intent": choices[intent],
                "origin": "Paris",
                "destination": None if city == "Not specified" else city,
                "start": start,
                "end": end,
                "adults": adults,
                "budget_cents": euros * 100,
                "preferences": {"interests": interests, "indoor_only": indoor},
            },
            tools=snapshot_registry() if snapshot else None,
        )
    except (ValidationError, ValueError) as error:
        st.error(str(error))
        st.stop()
    label = "Archived data" if snapshot else "All data is synthetic."
    st.caption(f"Local run #{save(state)} · {label}")
    if snapshot and state.request.destination:
        for kind, task in (("flights", "transport"), ("hotels", "accommodation")):
            if (
                choices[intent] in ("planning", task)
                and not (DATA / "offers" / f"{city}-{kind}.json").exists()
            ):
                st.warning(f"No local {kind} snapshot for {city}. See docs/DATA_SOURCES.md.")
        if choices[intent] in ("planning", "activities") and not (
            state.results.activities and state.results.activities.weather
        ):
            st.caption("No forecast used for these dates.")
        with st.expander("City guide and local datasets"):
            guide = next(rows("wiki", city))
            st.text(guide["text"])
            st.link_button("Wikivoyage contributors · CC BY-SA", guide["url"])
            st.caption(
                "© OpenStreetMap contributors · ODbL · https://www.openstreetmap.org/copyright"
            )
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
    if state.issue:
        st.warning(state.issue.message + " " + ", ".join(state.issue.missing))
    elif state.plan:
        plan = state.plan
        b = plan.budget
        st.metric("Group total", f"{b.total_cents / 100:.2f} €")
        st.caption("Excludes meals and local travel. Check opening hours before visiting.")
        st.table(
            [
                {"Item": label, "Group (€)": value / 100}
                for label, value in [
                    (f"Flight {plan.flight.name}", b.transport_cents),
                    (plan.stay.name, b.accommodation_cents),
                    ("Activities", b.activities_cents),
                ]
            ]
        )
        for day in plan.days:
            st.write(
                day.day.strftime("%Y-%m-%d"),
                " · ",
                day.activity.name if day.activity else "Free time",
            )
    else:
        r = state.results
        for f in r.flights or []:
            st.write(f"{f.name} · {f.roundtrip_cents * adults / 100:.2f} € for the group")
        for s in r.stays or []:
            st.write(f"{s.name} · {s.nightly_cents * (end - start).days / 100:.2f} € for the stay")
        if r.activities:
            for a in r.activities.options:
                st.write(f"{a.name} · {a.admission_cents * adults / 100:.2f} € for the group")
    with st.expander("Execution trace", expanded=True):
        st.table([e.model_dump() for e in state.trace])
    with st.expander("JSON results and sources"):
        st.json(state.model_dump(mode="json"))
