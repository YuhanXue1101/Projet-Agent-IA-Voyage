"""Synthetic catalogue. All prices in euro cents."""

from datetime import date, timedelta

from .models import Activities, Activity, Flight, Request, Source, Stay, Weather

SOURCE = Source(kind="synthetic", provider="TravelAgent fixtures v1", as_of="2026-12-01T00:00:00Z")
START = date(2027, 5, 10)
END = date(2027, 5, 14)
# Return fare, nightly rate, minutes, local offset, activity names.
CITIES = {
    "Rome": (
        12000,
        9000,
        125,
        "+02:00",
        ("Forum", "Galerie romaine", "Atelier de pâtes", "Jardins", "Musée antique"),
    ),
    "Barcelone": (
        9500,
        11000,
        105,
        "+02:00",
        ("Quartier gothique", "Galerie catalane", "Marché couvert", "Plage", "Musée maritime"),
    ),
    "Lisbonne": (
        15500,
        7800,
        150,
        "+01:00",
        ("Alfama", "Musée du fado", "Atelier de pâtisserie", "Belvédère", "Musée des azulejos"),
    ),
}


def flights(q: Request) -> list[Flight]:
    if (q.start, q.end) != (START, END):
        return []
    price, _, minutes, offset, _ = CITIES[q.destination]
    return [
        Flight(
            city=q.destination,
            source=SOURCE,
            origin="Paris",
            name=name,
            outbound=f"{START}T{hour}:00:00+02:00",
            inbound=f"{END}T19:00:00{offset}",
            minutes_each_way=minutes,
            roundtrip_cents=price + extra,
        )
        for name, hour, extra in [("Eco", "09", 0), ("Flex", "07", 6500)]
    ]


def stays(q: Request) -> list[Stay]:
    if not START <= q.start < q.end <= END:
        return []
    rate = CITIES[q.destination][1]
    return [
        Stay(
            city=q.destination,
            source=SOURCE,
            name=name,
            start=START,
            end=END,
            capacity=size,
            nightly_cents=rate + extra,
        )
        for name, size, extra in [("Studio", 2, 0), ("Appartement", 4, 4500), ("Suite", 2, 9000)]
    ]


def activities(q: Request) -> Activities:
    names = CITIES[q.destination][-1]
    details = [
        ("histoire", False, 1600),
        ("culture", True, 1200),
        ("gastronomie", True, 3000),
        ("nature", False, 0),
        ("histoire", True, 1000),
    ]
    options = [
        Activity(
            city=q.destination,
            source=SOURCE,
            name=name,
            category=category,
            indoor=indoor,
            admission_cents=price,
        )
        for name, (category, indoor, price) in zip(names, details, strict=True)
    ]
    weather = [
        Weather(
            city=q.destination,
            source=SOURCE,
            day=START + timedelta(days=i),
            rain=i in (1, 4),
            temperature_c=18 + i + list(CITIES).index(q.destination),
        )
        for i in range(5)
    ]
    return Activities(options=options, weather=[w for w in weather if q.start <= w.day <= q.end])
