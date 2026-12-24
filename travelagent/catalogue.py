"""Local-only adapters for dated, reproducible observations."""

import csv
from dataclasses import replace
from datetime import date
from pathlib import Path

from pydantic import TypeAdapter

from .collect_offers import ADULTS, END, ROUTES, START
from .models import Activities, Activity, Flight, Request, Source, Stay, Weather
from .tools import registry

DATA = Path(__file__).resolve().parents[1] / "data"


def rows(dataset, city):
    if city not in ROUTES or dataset not in {"places", "airbnb", "weather", "wiki", "climate"}:
        raise ValueError("Unknown dataset or city")
    with (DATA / dataset / f"{city}.csv").open(encoding="utf-8", newline="") as file:
        yield from csv.DictReader(file)


def offers(q, kind):
    if (str(q.start), str(q.end), q.adults) != (START, END, ADULTS):
        return []
    path = DATA / "offers" / f"{q.destination}-{kind}.json"
    if not path.exists():
        return []
    schema = list[Flight] if kind == "flights" else list[Stay]
    return TypeAdapter(schema).validate_json(path.read_bytes())


def activities(q: Request):
    weather = []
    for row in rows("weather", q.destination):
        day = date.fromisoformat(row["day"])
        if q.start <= day <= q.end:
            weather.append(
                Weather(
                    city=q.destination,
                    day=day,
                    temperature_c=float(row["temperature_c"]),
                    rain=float(row["precipitation_mm"]) > 0,
                    source=Source(
                        kind="historical", provider="Open-Meteo forecast", as_of=row["captured_at"]
                    ),
                )
            )
    options = []
    names = set()
    for row in rows("places", q.destination):
        if row["fee"] != "no" or row["name"] in names:
            continue
        category = row["category"]
        if row["indoor"] not in ("yes", "no", "room") and category not in (
            "park",
            "viewpoint",
            "museum",
            "gallery",
        ):
            continue
        names.add(row["name"])
        indoor = row["indoor"] in ("yes", "room") or (
            not row["indoor"] and category in ("museum", "gallery")
        )
        if q.preferences.indoor_only and row["indoor"] not in ("yes", "room"):
            continue
        options.append(
            Activity(
                city=q.destination,
                name=row["name"],
                category="nature" if category in ("park", "viewpoint") else "culture",
                indoor=indoor,
                admission_cents=0,
                source=Source(
                    kind="estimated",
                    provider="OpenStreetMap " + row["osm_id"],
                    as_of=row["captured_at"],
                ),
            )
        )
    return Activities(weather=weather, options=options)


def archived_stays(q: Request) -> list[Stay]:
    """Return only quotes for the exact occupancy and stay originally requested."""
    return offers(q, "hotels")


def snapshot_registry():
    tools = registry(accommodation=archived_stays)
    for name, fetch in (
        ("transport", lambda q: offers(q, "flights")),
        ("activities", activities),
    ):
        tools[name] = replace(tools[name], fetch=fetch)
    return tools
