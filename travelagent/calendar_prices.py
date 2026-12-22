"""Offline calendar estimates for two adults, without invented timetables."""

import csv
from collections import defaultdict
from datetime import date, timedelta

from .may import LENGTHS, ROOT, ROUTES


def calendar_rows(city, kind):
    if city not in ROUTES or kind not in {"hotels", "flights"}:
        raise ValueError("Unknown city or dataset")
    with (ROOT / f"{city}-{kind}.csv").open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def hotel_totals(rates, start, end):
    if end <= start:
        raise ValueError("Return date must follow departure.")
    indexed = defaultdict(dict)
    for r in rates:
        if r["adults"] == "2":
            indexed[r["hotel"]][date.fromisoformat(r["night"])] = int(r["eur_cents"])
    nights = [start + timedelta(days=i) for i in range((end - start).days)]
    return sorted(
        (sum(days[d] for d in nights), hotel)
        for hotel, days in indexed.items()
        if all(d in days for d in nights)
    )


def comparisons(city, nights):
    rates = calendar_rows(city, "hotels")
    result = []
    for r in calendar_rows(city, "flights"):
        start, end = date.fromisoformat(r["departure"]), date.fromisoformat(r["return"])
        if (end - start).days != nights or r["adults"] != "2":
            continue
        options = hotel_totals(rates, start, end)
        fare = int(r["group_eur_cents"])
        cost, name = options[0] if options else (None, None)
        result.append(
            {
                "departure": start,
                "return": end,
                "flight_cents": fare,
                "hotel": name,
                "stay_cents": cost,
                "total_cents": fare + cost if cost is not None else None,
            }
        )
    return sorted(result, key=lambda r: r["departure"])


def export():
    """Rebuild the team comparison table from local calendar files."""
    with (ROOT / "comparisons.csv").open("w", encoding="utf-8", newline="") as file:
        fields = [
            "city",
            "adults",
            "nights",
            "departure",
            "return",
            "flight_cents",
            "hotel",
            "stay_cents",
            "total_cents",
        ]
        writer = csv.DictWriter(file, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for city in ROUTES:
            for nights in LENGTHS:
                for trip in comparisons(city, nights):
                    writer.writerow(dict(trip, city=city, adults=2, nights=nights))


if __name__ == "__main__":
    export()
