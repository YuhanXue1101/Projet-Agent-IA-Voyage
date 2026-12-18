from datetime import date

import streamlit as st
from pydantic import ValidationError

from travelagent.harness import run
from travelagent.store import save

st.set_page_config(page_title="TravelAgent", page_icon="🧭")
st.title("TravelAgent")
st.caption("Simulation hors ligne · Départ de Paris · Catalogue du 10 au 14 mai 2027")
choices = {
    "Voyage complet": "planning",
    "Vol aller-retour": "transport",
    "Logement": "accommodation",
    "Activités": "activities",
}
with st.form("trip"):
    left, right = st.columns(2)
    intent = left.selectbox("Recherche", choices.keys())
    city = right.selectbox("Destination", ["Rome", "Barcelone", "Lisbonne", "À préciser"])
    start = left.date_input("Départ", date(2027, 5, 10))
    end = right.date_input("Retour", date(2027, 5, 14))
    adults = left.number_input("Adultes", 1, 20, 2)
    euros = right.number_input("Budget du groupe (€)", 0, value=1000)
    tags = ["histoire", "culture", "gastronomie", "nature"]
    interests = st.multiselect("Centres d’intérêt", tags, default=tags[:3])
    indoor = st.checkbox("Activités en intérieur uniquement")
    submit = st.form_submit_button("Rechercher", type="primary")

if submit:
    try:
        state = run(
            {
                "intent": choices[intent],
                "origin": "Paris",
                "destination": None if city == "À préciser" else city,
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
    st.caption(f"Exécution locale n° {save(state)} · Toutes les données sont fictives.")
    if state.issue:
        st.warning(state.issue.message + " " + ", ".join(state.issue.missing))
    elif state.plan:
        plan = state.plan
        b = plan.budget
        st.metric("Total du groupe", f"{b.total_cents / 100:.2f} €")
        st.caption("Hors repas et déplacements locaux. Horaires de visite à confirmer.")
        st.table(
            [
                {"Poste": label, "Groupe (€)": value / 100}
                for label, value in [
                    (f"Vol {plan.flight.name}", b.transport_cents),
                    (plan.stay.name, b.accommodation_cents),
                    ("Activités", b.activities_cents),
                ]
            ]
        )
        for day in plan.days:
            st.write(
                day.day.strftime("%d/%m"),
                " · ",
                day.activity.name if day.activity else "Temps libre",
            )
    else:
        r = state.results
        for f in r.flights or []:
            st.write(f"{f.name} · {f.roundtrip_cents * adults / 100:.2f} € pour le groupe")
        for s in r.stays or []:
            st.write(
                f"{s.name} · {s.nightly_cents * (end - start).days / 100:.2f} € pour le séjour"
            )
        if r.activities:
            for a in r.activities.options:
                st.write(f"{a.name} · {a.admission_cents * adults / 100:.2f} € pour le groupe")
    with st.expander("Trace d’exécution", expanded=True):
        st.table([e.model_dump() for e in state.trace])
    with st.expander("Résultat JSON et sources"):
        st.json(state.model_dump(mode="json"))
