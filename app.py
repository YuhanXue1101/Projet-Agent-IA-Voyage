from datetime import date

import streamlit as st
from pydantic import ValidationError

from travelagent.harness import run
from travelagent.store import save

st.set_page_config(page_title="TravelAgent", page_icon="🧭")
st.title("TravelAgent")
st.caption("Offline simulation · From Paris · Sample dates May 10–14, 2027")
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
            }
        )
    except (ValidationError, ValueError) as error:
        st.error(str(error))
        st.stop()
    st.caption(f"Local run #{save(state)} · All data is synthetic.")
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
